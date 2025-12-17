# build-redis-with-cpp

Redis is a highly performant in-memory database capable of handling large data sets. This project implements a Redis-compatible server in C++ following the guidelines from [build-your-own.org](https://build-your-own.org).

## Architecture

The project is built using a non-blocking event loop with a custom protocol parser and several efficient data structures.

```mermaid
graph TD
    Client["Client Application"] -->|TCP Connection| Server["Redis Server"]
    
    subgraph Server ["Redis Server"]
        EventLoop["Event Loop (Poll)"]
        ConnHandler["Connection Handler"]
        Parser["Protocol Parser (TLV)"]
        Dispatcher["Command Dispatcher"]
        
        subgraph DataStore ["In-Memory Data Store"]
            HashMap["Global Hash Map"]
            ZSets["Sorted Sets (AVL + Hash)"]
        end
        
        subgraph Background ["Background Tasks"]
            ThreadPool["Thread Pool (Async Deletion)"]
            Timers["Timers (Idle & TTL)"]
        end
        
        EventLoop --> ConnHandler
        ConnHandler --> Parser
        Parser --> Dispatcher
        Dispatcher --> HashMap
        Dispatcher --> ZSets
        
        EventLoop --> Timers
        Dispatcher -.->|Heavy Tasks| ThreadPool
    end
```

## Features

This implementation includes the following key features from the "Build Your Own Redis" guide:

1.  **Event Loop**: Uses `poll()` for non-blocking I/O handling.
2.  **Protocol**: Custom TLV (Type-Length-Value) serialization for command parsing and responses.
3.  **Data Structures**:
    *   **Hashtables**: Chaining and Open Addressing hybrid for efficient key-value storage.
    *   **AVL Trees**: Self-balancing binary search trees used for Sorted Sets (`ZSET`).
    *   **Heap**: Used for managing TTL (Time-To-Live) expiration timers.
4.  **Async Operations**: Thread pool implementation for handling heavy tasks (e.g., deleting large sets) without blocking the main event loop.
5.  **Commands Implemented**:
    *   `GET`, `SET`, `DEL`
    *   `KEYS`
    *   `ZADD`, `ZREM`, `ZSCORE`, `ZQUERY`
    *   `PEXPIRE`, `PTTL`

## How to Run

### Prerequisites
*   C++ Compiler (g++) supporting C++11
*   Linux environment or WSL (Windows Subsystem for Linux)
*   `pthread` library

### Build
Compile the server using the following command:

```bash
g++ -std=c++11 -pthread -o redis_server server.cpp avl.cpp hashtable.cpp heap.cpp thread_pool.cpp zset.cpp
```

### Run Server
Start the server on default port `1234`:

```bash
./redis_server
```

### Run Client / Tests
You can use `netcat` to verify connectivity:

```bash
nc localhost 1234
```

Or run the provided Python test script (ensure `server` is running first):

```bash
python3 redis_test.py
```

## Protocol Specification
The server uses a binary protocol where each message is prefixed with a 4-byte length header.
*   **Request**: `[Total Len (4B)] [Num Args (4B)] [Len1 (4B)] [Arg1] [Len2] [Arg2] ...`
*   **Response**: `[Total Len (4B)] [Type Byte] [Value...]`

## File Structure & Component Overview

This section explains the role of each file and how they interact to build the Redis system.

### Core System
*   **`server.cpp`**: The heart of the application. It implements the `main()` function, initializes the `socket`, and runs the **Event Loop** using `poll()`. It handles:
    *   Accepting new TCP connections.
    *   Reading/Writing data (Non-blocking I/O).
    *   Parsing the custom protocol.
    *   Dispatching commands (`do_get`, `do_set`, etc.) to the data store.
    *   Managing global state (`g_data`) containing the data store and timers.
*   **`client.cpp`**: A reference client implementation that acts as a driver to interact with the server. It demonstrates how to serialize requests according to the custom protocol and parse the server's binary responses.
*   **`common.h`**: Shared utility macros and definitions used across multiple translation units, such as `container_of` for intrusive data structures.

### Data Structures (The "Database")
Redis is essentially a wrapper around efficient data structures.
*   **`hashtable.h` / `hashtable.cpp`**: Implements the global Key-Value store. It uses a hybrid approach (Open Addressing / Chaining) to map string keys to `Entry` objects. This is the primary lookup mechanism for O(1) access.
*   **`avl.h` / `avl.cpp`**: Implements a self-balancing **AVL Tree**. This provides the underlying mechanism for ordered data. It allows O(log N) insertion, deletion, and lookup, which is critical for Sorted Sets.
*   **`zset.h` / `zset.cpp`**: Implements the **Sorted Set (`ZSET`)** data type. It combines a Hashtable (for fast name lookup) and an AVL Tree (for ordering by score). This dual-structure approach allows querying by both key and range/rank efficiently.
*   **`heap.h` / `heap.cpp`**: Implements a binary **Heap**. It is used exclusively for managing **TTL (Time-To-Live)** timers. The heap allows the server to efficiently tracking the next expiring key (min-heap property) to expire keys automatically.
*   **`list.h`**: A header-only implementation of an intrusive doubly linked list. It is used for managing lists of idle client connections and other internal queues.

### Concurrency & Background Tasks
*   **`thread_pool.h` / `thread_pool.cpp`**: Implements a simple thread pool using `pthread`. Redis is single-threaded for command processing, but heavy background tasks (like recursively deleting a massive Sorted Set) are offloaded to this thread pool to prevent blocking the main Event Loop.

### Testing
*   **`redis_test.py`**: A Python automation script that connects to the running server and executes end-to-end integration tests. It verifies the correctness of `SET`, `GET`, `DEL`, and protocol handling.

## Demo
Visual assets and diagrams are available in the `img/` folder.
