mavproxy.exe --master=COM3 --baudrate=57600 --out=udp:127.0.0.1:14550 --out=udp:127.0.0.1:14551

Для WIN11
mavproxy.exe --master=COM3 --master=COM4 --master=COM6 --baudrate=57600 --streamrate=-1 --out=udp:127.0.0.1:14550 --out=udp:127.0.0.1:14551 --out=udpin:127.0.0.1:14552
