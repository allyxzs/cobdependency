       IDENTIFICATION DIVISION.
       PROGRAM-ID. MAIN.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-SERVICE PIC X(12).
       PROCEDURE DIVISION.
           COPY CUSTOMER-REC.
           CALL 'CUSTOMER-SVC'.
      *    Dinamica resolvida pelo MOVE literal abaixo:
           MOVE 'AUDIT-SVC' TO WS-SERVICE.
           CALL WS-SERVICE.
      *    Programa nao enviado de proposito (aparece como ausente):
           CALL 'PAYMENT-SVC'.
           GOBACK.
