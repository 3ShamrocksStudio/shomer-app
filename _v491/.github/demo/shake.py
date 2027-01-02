"""v454: shake the emulator through its console (accelerometer, m/s^2). Usage: shake.py [seconds]
A 3 Hz back-and-forth at about 3.4 g with a dip between peaks, like a hand shaking a phone.
(c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import os, socket, sys, time
tok = open(os.path.expanduser('~/.emulator_console_auth_token')).read().strip()
s = socket.create_connection(('127.0.0.1', 5554), timeout=10)
def rd():
    time.sleep(0.05)
    try: s.setblocking(False); return s.recv(65536).decode(errors='ignore')
    except Exception: return ''
    finally: s.setblocking(True)
print(rd()); s.sendall(('auth %s\n' % tok).encode()); print(rd())
def acc(x, y, z): s.sendall(('sensor set acceleration %.2f:%.2f:%.2f\n' % (x, y, z)).encode())
dur = float(sys.argv[1]) if len(sys.argv) > 1 else 1.6
mode = sys.argv[2] if len(sys.argv) > 2 else 'shake'
t0 = time.time(); n = 0
if mode == 'shake':
    while time.time() - t0 < dur:
        for x in (32.0, 0.0, -32.0, 0.0):   # peak, dip, opposite peak, dip: one peak every ~170 ms
            acc(x, 0.0, 9.81); time.sleep(0.085)
        n += 2
else:   # gait: 'run' = 3 Hz strikes of 3.2 g, 'walk' = 1.9 Hz strikes of 1.7 g (a ~40 ms spike per step)
    hz, g = (3.0, 3.2) if mode == 'run' else (1.9, 1.7)
    while time.time() - t0 < dur:
        acc(0.8, 0.0, 9.81 * g); time.sleep(0.04); acc(0.0, 0.0, 9.81); time.sleep(1.0 / hz - 0.04); n += 1
acc(0.0, 0.0, 9.81); time.sleep(0.2)
print('shake peaks sent', n, 'in %.2f s' % (time.time() - t0)); print(rd())
s.sendall(b'quit\n'); s.close()
