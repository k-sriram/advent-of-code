      PROGRAM DAY02
      IMPLICIT NONE
      LOGICAL DEBUG
      PARAMETER (DEBUG = .FALSE.)

      INTEGER COLNUM, CDIST

      INTEGER I
      INTEGER MAXLEN
      PARAMETER (MAXLEN = 10000)
      CHARACTER*(MAXLEN) RPROG
      INTEGER DIST, CURWP, DESTWP
      DATA DIST, CURWP /0, 6/
      INTEGER COUNTS(6)
      DATA COUNTS /6*0/

      IF (DEBUG) WRITE(0, '(A)') 'DEBUG MODE'

      READ(*, '(A)') RPROG
C     Check if input filled the buffer.
      IF (RPROG(MAXLEN:MAXLEN) .NE. ' ') THEN
         WRITE(0,'(A)') 'Input fills buffer; increase MAXLEN'
         STOP 1
      END IF

      DO 10 I = 1, MAXLEN
C     Break if we reach the end of the string.
         IF (RPROG(I:I) .EQ. ' ') GO TO 20

         DESTWP = COLNUM(RPROG(I:I))
         DIST = DIST + CDIST(CURWP, DESTWP)

         IF (DEBUG) THEN
            WRITE(0, '(I6,2I3)') DIST, CURWP, DESTWP
         END IF

         CURWP = DESTWP

C     Record counts of each colour of waypoint for Part 2.
         COUNTS(DESTWP) = COUNTS(DESTWP) + 1
   10 CONTINUE
   20 CONTINUE

      PRINT '(I0)', DIST

C     Part 2
      DIST = 0
      CURWP = 6
      DO 30 I = 6, 1, -1
         IF (COUNTS(I) .GT. 0) THEN
            DIST = DIST + CDIST(CURWP, I) + 6 * (COUNTS(I) - 1)
            CURWP = I
         END IF
   30 CONTINUE

      PRINT '(I0)', DIST
      END

C     COLNUM returns the index of the colour character CH in the string.
      INTEGER FUNCTION COLNUM(CH)
      IMPLICIT NONE
      CHARACTER*1 CH

      COLNUM = INDEX('oygbvr', CH)
      RETURN
      END

C     CDIST returns the distance from CURWP to DESTWP, the colour
C     indices of the current and destination waypoints.
      INTEGER FUNCTION CDIST(CURWP, DESTWP)
      IMPLICIT NONE
      INTEGER CURWP, DESTWP

C     Basically modular subtraction, but same values gives 6, not 0.
      IF (DESTWP .GT. CURWP) THEN
         CDIST = DESTWP - CURWP
      ELSE
         CDIST = DESTWP - CURWP + 6
      ENDIF
      RETURN
      END