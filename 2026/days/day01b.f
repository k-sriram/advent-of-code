      PROGRAM DAY01
      LOGICAL DEBUG
      PARAMETER (DEBUG = .FALSE.)

      INTEGER MAXID
      PARAMETER (MAXID = 999)
      INTEGER ID
      INTEGER COUNTS(MAXID)
      DATA COUNTS /MAXID*0/
      INTEGER IDHEAP(3), IMIN
      DATA IDHEAP, IMIN /3*0, -3/
      INTEGER RESULT

      IF (DEBUG) WRITE(0, '(A)') 'NO DEBUG STATEMENTS IN THIS PROGRAM'

C     Read the input file and count each value. To do that we use an
C     array of counts.
   10 READ(*, *, END=20) ID
         IF ((ID .GT. 0) .AND. (ID .LE. MAXID)) THEN
            COUNTS(ID) = COUNTS(ID) + 1
         END IF
         GO TO 10
   20 CONTINUE

      CALL MAXN(COUNTS, MAXID, 3, IDHEAP, .FALSE.)
      RESULT = IDHEAP(1) * IDHEAP(2) * IDHEAP(3)
      PRINT '(I0)', RESULT


C     Part 2
      CALL MAXN(COUNTS, MAXID, 3, IDHEAP, .TRUE.)
      RESULT = IDHEAP(1) * IDHEAP(2) * IDHEAP(3)
      PRINT '(I0)', RESULT
      END

C     MAXN finds the N largest values in an array of size NA.
      SUBROUTINE MAXN(A, NA, N, IMAXN, LREV)
      IMPLICIT NONE
      INTEGER NA, N
      INTEGER A(NA), IMAXN(N)
      LOGICAL LREV
      INTEGER IMIN, IA, IIM
      INTEGER CMPMUL

      IF (N .GT. NA) THEN
         WRITE(0, '(A)') 'N is greater than NA'
         STOP 1
      END IF

      IF (LREV) THEN
         CMPMUL = -1
      ELSE
         CMPMUL = 1
      END IF

      IMIN = -N
      DO 10 IA = 1, NA
         IF (A(IA) .EQ. 0) GO TO 10
         IF (IMIN .LT. 0) THEN
            IMAXN(-IMIN) = IA
            IMIN = IMIN + 1
         ELSE
            IF (CMPMUL * (A(IA) - A(IMAXN(IMIN))) .GT. 0) THEN
               IMAXN(IMIN) = IA
               IMIN = 0
            END IF
         END IF
         IF (IMIN .EQ. 0) THEN
            IMIN = 1
            DO 5 IIM = 2, N
               IF (CMPMUL * (A(IMAXN(IMIN)) - A(IMAXN(IIM))) .GT. 0)
     *            IMIN = IIM
    5       CONTINUE
         END IF
   10 CONTINUE
      END
