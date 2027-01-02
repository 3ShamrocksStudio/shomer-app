"""v454: press a volume key N times at the hardware level (emulator console), ~250 ms apart.
`input keyevent` takes 1.5-2 s per key on a software-GPU emulator, slower than any real hand.
(c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import os, socket, sys, time
tok = open(os.path.expanduser('~/.emulator_console_auth_token')).read().strip()
s = socket.create_connection(('127.0.0.1', 5554), timeout=10)
time.sleep(0.2); s.sendall(('auth %s\n' % tok).encode()); time.sleep(0.2)
key = sys.argv[1] if len(sys.argv) > 1 else 'KEY_VOLUMEUP'; n = int(sys.argv[2]) if len(sys.argv) > 2 else 5
for i in range(n):
    s.sendall(('event send EV_KEY:%s:1 EV_SYN:0:0\n' % key).encode()); time.sleep(0.08)
    s.sendall(('event send EV_KEY:%s:0 EV_SYN:0:0\n' % key).encode()); time.sleep(0.17)
time.sleep(0.3); s.setblocking(False)
try: print(s.recv(65536).decode(errors='ignore').replace('\r', ''))
except Exception: pass
print('sent', n, key); s.sendall(b'quit\n'); s.close()
