import socket
import struct
import time

def send_req(sock, args):
    # Calculate body length
    body_len = 4  # Number of args
    for arg in args:
        body_len += 4 + len(arg)
    
    # Header: Total Body Length
    msg = struct.pack('<I', body_len)
    
    # Body: Number of args
    msg += struct.pack('<I', len(args))
    
    # Body: Each argument
    for arg in args:
        arg_bytes = arg.encode('utf-8')
        msg += struct.pack('<I', len(arg_bytes))
        msg += arg_bytes
        
    sock.sendall(msg)
    
    # Read response header (4 bytes length)
    len_bytes = sock.recv(4)
    if not len_bytes:
        raise Exception("Server closed connection")
    res_len = struct.unpack('<I', len_bytes)[0]
    
    # Read response body
    res_body = sock.recv(res_len)
    return res_body

def parse_res(data):
    if len(data) < 1:
        return "Empty"
    type_byte = data[0]
    
    # SER_NIL = 0
    if type_byte == 0:
        return "(nil)"
    # SER_ERR = 1
    elif type_byte == 1:
        code = struct.unpack('<I', data[1:5])[0]
        msg_len = struct.unpack('<I', data[5:9])[0]
        msg = data[9:9+msg_len].decode()
        return f"(err) {code} {msg}"
    # SER_STR = 2
    elif type_byte == 2:
        str_len = struct.unpack('<I', data[1:5])[0]
        return data[5:5+str_len].decode()
    # SER_INT = 3
    elif type_byte == 3:
        val = struct.unpack('<q', data[1:9])[0]
        return f"(int) {val}"
    # SER_ARR = 4
    elif type_byte == 4:
        # Simplified array parsing (just show length)
        arr_len = struct.unpack('<I', data[1:5])[0]
        return f"(arr) len={arr_len} ..."
        
    return f"Unknown type: {type_byte}"

def run_tests():
    host = 'localhost'
    port = 1234
    
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.connect((host, port))
        print("Connected to server.")
        
        def execute(args):
            print(f"> {' '.join(args)}")
            
            # 1. Serialize
            body_len = 4
            for arg in args:
                body_len += 4 + len(arg)
            msg = struct.pack('<I', body_len)
            msg += struct.pack('<I', len(args))
            for arg in args:
                arg_bytes = arg.encode('utf-8')
                msg += struct.pack('<I', len(arg_bytes))
                msg += arg_bytes
            
            sock.sendall(msg)
            
            # 2. Receive
            len_bytes = sock.recv(4)
            if not len_bytes:
                print("Server closed.")
                return
            res_len = struct.unpack('<I', len_bytes)[0]
            res_body = sock.recv(res_len)
            print(f"< {parse_res(res_body)}")

        execute(["set", "k", "v"])
        execute(["get", "k"])
        execute(["del", "k"])
        execute(["get", "k"])
        
    except Exception as e:
        print(f"Error: {e}")
    finally:
        sock.close()

if __name__ == "__main__":
    run_tests()
