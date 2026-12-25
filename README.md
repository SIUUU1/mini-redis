# Mini Redis

해시맵, 이중 연결 리스트, 최소 힙을 직접 구현해 만든 CLI 기반 In-Memory Key-Value 저장소입니다.
Redis의 String 명령어, LRU 자동 제거, TTL 만료를 지원합니다.

- Python 3.8 이상, 외부 라이브러리 없음
- `dict`, `set`, `collections` 미사용 (`tests/test_constraints.py`가 소스 코드를 검사)

## 실행

```bash
python3 main.py              # 실행 (종료: exit, quit, Ctrl+C, Ctrl+D)
python3 -m unittest          # 테스트 48개 실행
```

## 폴더 구조

```
mini-redis/
├── main.py                          실행 파일
├── mini_redis/
│   ├── cli.py                       REPL (입력 → 실행 → 출력 반복)
│   ├── parser.py                    토큰 분리, 정수 해석
│   ├── commands.py                  명령어 처리, Redis 스타일 출력, 에러 표준
│   ├── store.py                     저장소 엔진 (해시맵 + LRU + TTL)
│   ├── pubsub.py                    보너스 5: Pub/Sub
│   └── structures/
│       ├── doubly_linked_list.py    이중 연결 리스트
│       ├── hash_map.py              해시맵 (체이닝)
│       ├── min_heap.py              최소 힙
│       ├── dynamic_array.py         보너스 1: 동적 배열
│       ├── binary_tree.py           보너스 3: 이진 트리와 순회
│       └── binary_search_tree.py    보너스 4: 이진 탐색 트리
├── STACK_QUEUE_DEQUE.md             보너스 2: 스택/큐/덱 정리
└── tests/                           단위 테스트
```

## 명령어

| 명령어 | 설명 | 출력 |
|---|---|---|
| `SET key value` | 저장. 기존 키면 값을 바꾸고 TTL 삭제 | `OK` |
| `GET key` | 조회. 성공하면 LRU 갱신 | `"value"` / `(nil)` |
| `DEL key` | 삭제 | `(integer) 1` / `0` |
| `EXISTS key` | 존재 여부 | `(integer) 1` / `0` |
| `DBSIZE` | 전체 키 개수 | `(integer) N` |
| `KEYS`, `KEYS *` | 전체 키 목록 (순서 없음). 다른 패턴은 지원하지 않음 | `1. "key"` ... / `(empty array)` |
| `CONFIG SET maxmemory bytes` | 최대 메모리 설정. 0은 무제한 | `OK` |
| `INFO memory` | 메모리 사용량, 제한, 제거된 키 수 | 3줄 |
| `EXPIRE key seconds` | 만료 시간 설정. 0 이하면 즉시 삭제 | `(integer) 1` / `0` |
| `TTL key` | 남은 초. 만료 시간 없음 -1, 키 없음 -2 | `(integer) N` |
| `SUBSCRIBE channel` | 채널 구독 (보너스) | 구독 확인 메시지 |
| `PUBLISH channel message` | 메시지 발행 (보너스) | `(integer) 구독자 수` |

공백이 있는 값은 큰따옴표로 감쌉니다: `SET msg "hello world"`.
명령어는 대소문자를 구분하지 않습니다.

## 실행 예시

과제 문서의 예시를 실제로 실행한 결과입니다.

```
mini-redis> CONFIG SET maxmemory 30
OK
mini-redis> SET user:1 "Alice"
OK
mini-redis> SET user:2 "Bob"
OK
mini-redis> SET user:3 "Charlie"
OK
mini-redis> GET user:1
(nil)
mini-redis> INFO memory
used_memory:22
maxmemory:30
evicted_keys:1
mini-redis> KEYS
1. "user:2"
2. "user:3"
mini-redis> EXPIRE user:2 3
(integer) 1
mini-redis> TTL user:2
(integer) 2

(3초 경과 후)

mini-redis> GET user:2
(nil)
mini-redis> TTL user:2
(integer) -2
mini-redis> CONFIG SET maxmemory abc
(error) ERR value is not an integer or out of range
mini-redis> GET
(error) ERR wrong number of arguments for 'GET' command
mini-redis> HELLO
(error) ERR unknown command 'HELLO'
```

`user:3`을 저장하는 순간 사용량이 11 + 9 + 13 = 33바이트로 제한 30을 넘습니다.
그래서 가장 오래 쓰지 않은 `user:1`(11바이트)이 제거되고 22바이트가 남습니다.

## 전체 구조

키 하나의 정보는 `Entry` 객체 하나에 담깁니다. 해시맵은 키로 `Entry`를 찾고, `Entry`는 나머지 두 구조 안의 자기 노드를 가리킵니다.

```
HashMap: key ─▶ Entry (key, value, size)
                  ├─ lru_node ─▶ LRU 리스트의 노드   앞 = 최근 사용, 뒤 = 제거 1순위
                  └─ ttl_node ─▶ TTL 힙의 노드       맨 위 = 가장 빨리 만료
```

그래서 해시맵 조회 한 번이면 LRU 리스트와 힙에서는 탐색할 필요가 없습니다.

## 핵심 개념

### 1. 해시 함수와 체이닝

코드: `structures/hash_map.py`

**해시 함수**는 두 단계입니다.

1. UTF-8 바이트마다 `h = h * 31 + byte`를 누적합니다. 자리마다 31이 곱해지는 횟수가 달라서 `"ab"`와 `"ba"`가 다른 값이 됩니다.
2. `h ^ (h >> 16)`으로 상위 비트를 하위 비트에 섞습니다. 버킷 번호는 `hash % 버킷 수`이고 버킷 수가 2의 거듭제곱이라, 섞지 않으면 하위 비트만 쓰이기 때문입니다.

**충돌 해결.** 서로 다른 키가 같은 버킷에 배정될 수 있습니다. 버킷마다 이중 연결 리스트를 두고 충돌한 키를 이어 붙입니다. 조회할 때는 버킷 하나의 리스트만 따라가며 키를 비교합니다.

**확장.** 키가 많아지면 체인이 길어져 느려집니다. `키 개수 / 버킷 수`가 0.75를 넘으면 버킷을 2배로 늘리고 모든 키를 다시 배치합니다. 버킷 수가 바뀌면 `hash % 버킷 수`도 바뀌므로 재배치가 필요합니다. 한 번의 확장은 O(n)이지만 2배씩 늘려 드물게 일어나므로 `put`은 평균 O(1)입니다.

### 2. LRU 추적이 O(1)인 이유

코드: `store.py`의 `get`, `structures/doubly_linked_list.py`의 `move_to_front`

LRU에는 두 가지 작업이 필요한데, 한 자료구조만으로는 둘 다 빠르게 할 수 없습니다.

| | 키로 찾기 | 사용 순서 바꾸기 |
|---|---|---|
| 해시맵만 | O(1) | 순서 정보가 없음 |
| 연결 리스트만 | O(n) | 노드를 알면 O(1) |
| **둘을 조합** | **O(1)** | **O(1)** |

`GET`은 해시맵으로 `Entry`를 찾고, `entry.lru_node`를 리스트 맨 앞으로 옮깁니다.
이중 연결 리스트의 노드는 앞뒤 이웃을 모두 알기 때문에 탐색 없이 떼어낼 수 있습니다.
단일 연결 리스트라면 앞 노드를 찾느라 O(n)이 걸립니다.
이렇게 하면 맨 뒤에는 항상 가장 오래 사용하지 않은 키가 남습니다.

### 3. TTL 관리에 힙이 적합한 이유

코드: `structures/min_heap.py`, `store.py`의 `_purge_expired`

만료 처리에서 필요한 질문은 "가장 먼저 만료되는 키가 무엇인가" 하나입니다.

| 방식 | 가장 빠른 만료 찾기 | 추가 |
|---|---|---|
| 정렬하지 않은 배열 | O(n) | O(1) |
| 정렬된 배열 | O(1) | O(n) |
| **최소 힙** | **O(1)** | **O(log n)** |

힙은 전체를 정렬하지 않고 최솟값만 맨 위에 유지하므로 양쪽 모두 빠릅니다.
맨 위 키가 아직 만료되지 않았다면 나머지도 만료되지 않은 것이므로 바로 멈출 수 있습니다.
`(expire_at, key)` 튜플은 앞 원소부터 비교되어 만료 시각 순서로 정렬됩니다.

### 4. 메모리 초과 시 LRU 제거 흐름

코드: `store.py`의 `set`, `_evict_if_needed`, `_remove_entry`

`SET key value`를 실행하면 다음 순서로 진행됩니다.

1. 만료된 키를 먼저 삭제합니다. 이미 만료된 키 때문에 살아 있는 키가 제거되는 일을 막습니다.
2. 새 엔트리의 크기 `len(utf8(key)) + len(utf8(value))`를 계산합니다. 이 크기 하나가 `maxmemory`를 넘으면 아무것도 바꾸지 않고 OOM 에러를 냅니다.
3. 값을 저장하고 LRU 맨 앞에 둡니다. 기존 키였다면 TTL을 지웁니다.
4. `used_memory += 새 크기 - 기존 크기`로 갱신합니다. 새 키의 기존 크기는 0입니다.
5. `used_memory > maxmemory`인 동안 LRU 맨 뒤 키를 제거합니다. 제거할 때마다 `used_memory`에서 그 크기를 빼고 `evicted_keys`를 1 늘립니다.

방금 저장한 키는 맨 앞에 있고 2번에서 크기를 확인했으므로 5번에서 제거되지 않습니다.

## 시간 복잡도

n은 전체 키 개수, m은 TTL이 있는 키 개수입니다.

| 연산 | 복잡도 | 이유 |
|---|---|---|
| `GET`, `EXISTS`, `TTL` | 평균 O(1) | 해시맵 조회, 노드 이동 |
| `SET`, `DEL` | 평균 O(1), TTL이 있던 키는 O(log m) | 힙에서 제거 |
| `EXPIRE` | O(log m) | 힙에 추가 |
| 만료 또는 LRU 제거 | 키 하나당 최대 O(log m) | 세 구조에서 제거 |
| `KEYS` | O(n) | 전체 버킷 순회 |

만료된 키가 쌓여 있으면 다음 명령이 그 키들을 한꺼번에 정리합니다.

## 설계 결정

과제 문서가 구현자에게 맡겼거나 명시하지 않은 부분입니다.

- **만료 처리 시점**: 백그라운드 스레드 없이, 저장소를 사용하는 명령을 실행하기 직전에 만료된 키를 모두 삭제합니다. 그래서 `DBSIZE`, `KEYS`, `INFO`에도 만료된 키가 나타나지 않습니다.
- **힙에서 즉시 제거**: lazy deletion은 삭제된 키의 기록이 힙에 남습니다. 이 구현은 힙 노드가 자기 위치를 기억하게 해서 `DEL`이나 덮어쓰기 때 O(log m)에 바로 제거합니다.
- **TTL 소수점**: 버립니다. 2.9초가 남았으면 2이므로, `EXPIRE key 3` 직후의 `TTL`은 과제 예시처럼 2입니다.
- **`maxmemory`를 현재 사용량보다 낮출 때**: 과제 규칙이 제거 시점을 "SET 이후"로 정하므로, 다음 `SET`에서 제거합니다.
- **`EXISTS`와 `TTL`**: LRU 순서를 바꾸지 않습니다. 과제 문서가 LRU 갱신 대상으로 `SET`과 `GET`만 지정합니다.
- **만료된 키**: `evicted_keys`에 세지 않습니다. 이 값은 메모리 부족으로 제거된 키만 뜻합니다.
- **파이썬 `list`**: `[None] * n`으로 만든 고정 길이 배열로만 사용합니다. 길이가 변하는 곳에는 직접 만든 `DynamicArray`를 씁니다.
- **`KEYS *`**: 패턴 매칭은 과제 범위 밖이지만, Redis에서 습관처럼 입력하는 `KEYS *`는 `KEYS`와 똑같이 처리합니다. `KEYS user:*`처럼 다른 패턴을 주면 결과가 틀리지 않도록 에러를 냅니다.

## 보너스 과제

| 보너스 | 구현 | 프로젝트에서 쓰이는 곳 |
|---|---|---|
| 1. 동적 배열 | `dynamic_array.py` | 힙의 내부 저장소, 토큰 목록, `KEYS` 결과 |
| 2. 스택/큐/덱 | `STACK_QUEUE_DEQUE.md` | 트리 순회, Pub/Sub, LRU |
| 3. 이진 트리 | `binary_tree.py` | 독립 모듈 (`from_level_order`로 힙과 같은 배열 표현 확인) |
| 4. BST | `binary_search_tree.py` | 독립 모듈 (중위 순회 = 정렬 결과) |
| 5. Pub/Sub | `pubsub.py` | `SUBSCRIBE`, `PUBLISH` 명령어 |

네트워크와 동시성은 과제 범위 밖이므로 Pub/Sub은 CLI 세션 하나가 구독자이자 발행자입니다.
메시지는 구독자별 큐에 쌓였다가 명령 실행 직후 출력됩니다.

```
mini-redis> SUBSCRIBE news
1. "subscribe"
2. "news"
3. (integer) 1
mini-redis> PUBLISH news "hello world"
(integer) 1
1. "message"
2. "news"
3. "hello world"
```
