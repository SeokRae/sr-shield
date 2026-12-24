# signal-inbox

외부 도구가 보내는 알림을 받아 저장하고, 구독한 주소로 전달하는 HTTP 서비스입니다.

```bash
javac -d out src/inbox/*.java
BUILDS_SECRET=... MONITORS_SECRET=... ADMIN_KEY=... java -cp out inbox.Main
```
