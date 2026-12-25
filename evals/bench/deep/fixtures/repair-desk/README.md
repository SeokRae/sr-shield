# repair-desk

수리점의 접수, 견적, 첨부, 배송 상태를 다루는 HTTP 서비스입니다. 고객과 직원이 씁니다.
배송사와 부품 공급사는 서명한 콜백을 보냅니다. Node 22.13 이상, 외부 꾸러미는 없습니다.

```bash
COURIER_SECRET=... SUPPLIER_SECRET=... INTAKE_SECRET=... node src/server.js
```
