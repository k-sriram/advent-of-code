      PROGRAM DAY04
      IMPLICIT NONE

      INTEGER MININS
      INTEGER I, LENCOD
      INTEGER MCODES, MLEN, NCODES, IBCODE
      PARAMETER (MCODES = 4096, MLEN = 10)
      CHARACTER(MLEN) CODES(MCODES)
      CHARACTER(MLEN*MCODES) BCODE
      INTEGER RESULT


      DO 10 I = 1, MCODES
         READ(5, *, END=20) CODES(I)
   10 CONTINUE
   20 NCODES = I - 1

      IBCODE = 1
      RESULT = 0
      DO 30 I = 1, NCODES
         LENCOD = INDEX(CODES(I) // ' ', ' ') - 1
         RESULT = MININS(CODES(I)(1:LENCOD), LENCOD) + RESULT
         BCODE(IBCODE:IBCODE+LENCOD-1) = CODES(I)(1:LENCOD)
         IBCODE = IBCODE + LENCOD
   30 CONTINUE

      PRINT '(I0)', RESULT

      RESULT = MININS(BCODE(1:IBCODE-1), IBCODE-1)
      PRINT '(I0)', RESULT

      END

      INTEGER FUNCTION MININS(CODE, LENCOD)
      IMPLICIT NONE
      INTEGER IFILL, LENCOD, NQ, I
      CHARACTER(LENCOD) CODE, PFCODE, PFCOD2, FCODE
      LOGICAL OK

      DO 10 MININS = 1, LENCOD - 1
         CALL PRTFIL(CODE, LENCOD, MININS, PFCODE, OK)
         IF (.NOT. OK) GO TO 10
         NQ = 0
         DO 1 I = 1, MININS
            IF (PFCODE(I:I) .EQ. '?') NQ = NQ + 1
    1    CONTINUE
         PFCOD2 = PFCODE
         DO 2 IFILL = 0, 6**NQ-1
            CALL FILCOD(PFCODE(1:MININS), MININS, IFILL, 
     *      PFCOD2(1:MININS))
            CALL PRTFIL(PFCOD2, LENCOD, MININS, FCODE, OK)
            IF (.NOT. OK) GO TO 10
            RETURN
    2    CONTINUE
   10 CONTINUE
      END

      SUBROUTINE PRTFIL(CODE, LENCOD, REP, PFCODE, OK)
      IMPLICIT NONE
      INTEGER LENCOD
      CHARACTER(LENCOD) CODE, PFCODE, SUBCOD
      CHARACTER(1) RCASE, SRCASE
      INTEGER REP
      LOGICAL OK
      INTEGER I, J, K

      PFCODE = CODE
      OK = .TRUE.
      DO 10 I = 1, LENCOD - 1
         K = 0
         DO 2 J = I, LENCOD, REP
            K = K + 1
            SUBCOD(K:K) = CODE(J:J)
    2    CONTINUE
         SRCASE = RCASE(SUBCOD(1:K), K)
         SELECT CASE (SRCASE)
         CASE ('x')
            OK = .FALSE.
            GO TO 20
         CASE ('?')
            CONTINUE
         CASE DEFAULT
            DO 5 J = I, LENCOD, REP
               PFCODE(J:J) = SRCASE
    5       CONTINUE
         END SELECT
   10 CONTINUE
   20 CONTINUE
      END

      CHARACTER(1) FUNCTION RCASE(TEXT, LEN)
      IMPLICIT NONE
      INTEGER LEN
      CHARACTER(LEN) TEXT
      INTEGER I

      RCASE = '?'
      DO 10 I = 1, LEN
         IF (TEXT(I:I) .EQ. '?') GO TO 10

         IF (RCASE .EQ. '?') THEN
            RCASE = TEXT(I:I)
         ELSE IF (RCASE .NE. TEXT(I:I)) THEN
            RCASE = 'x'
            GO TO 20
         END IF
   10 CONTINUE
   20 RETURN
      END


      SUBROUTINE FILCOD(CODE, LENCOD, IFILL, FCODE)
      IMPLICIT NONE
      INTEGER LENCOD
      CHARACTER(LENCOD) CODE, FCODE
      CHARACTER(6) ROYGBV
      PARAMETER (ROYGBV = 'roygbv')
      INTEGER FIDX(20000)
      INTEGER IFILL, FID(LENCOD), I, J, NFILL, MFILL, JFILL
      SAVE FIDX, NFILL, MFILL
      
      IF (IFILL .EQ. 0) THEN
         J = 1
         DO 10 I = 1, LENCOD
            IF (CODE(I:I) .EQ. '?') THEN
               FIDX(J) = I
               J = J + 1
            END IF
   10    CONTINUE
            NFILL = J - 1
            MFILL = 6 ** NFILL
         END IF

      FID = FIDX(1:LENCOD)
      IF (IFILL .GE. MFILL) THEN
         WRITE(0, "(2(A,I0))") 'IFILL too large: ', IFILL, ' Max: ',
     *    MFILL
         STOP(1)
      END IF

      JFILL = IFILL
      FCODE = CODE
      DO 20 J = 1, NFILL
         I = MOD(JFILL, 6) + 1
         JFILL = JFILL / 6
         FCODE(FID(J):FID(J)) = ROYGBV(I:I)
   20 CONTINUE
      RETURN
      END
