      PROGRAM DAY03
      IMPLICIT NONE
      LOGICAL DEBUG
      PARAMETER (DEBUG = .FALSE.)

      INTEGER MGRID
      PARAMETER (MGRID = 200)
      CHARACTER(MGRID) CINPUT(MGRID)
      LOGICAL MAP(MGRID, MGRID)
      INTEGER I, J, W, H, NROWS, NCOLS, RESULT

      IF (DEBUG) WRITE(0, '(A)') 'PART 1'

      NROWS = 0
      DO 10 I = 1, MGRID
         READ(5, *, END=20) CINPUT(I)
         NROWS = NROWS + 1
   10 CONTINUE
   20 CONTINUE

      DO 50 J = 1, MGRID
         IF (CINPUT(1)(J:J) .EQ. ' ') THEN
            NCOLS = J - 1
            GO TO 60
         END IF
   50 CONTINUE
   60 CONTINUE

      DO 30 I = 1, NROWS
         DO 40 J = 1, NCOLS
            IF (CINPUT(I)(J:J) .EQ. '#') THEN
               MAP(J, I) = .TRUE.
            ELSE
               MAP(J, I) = .FALSE.
            END IF
   40    CONTINUE
   30 CONTINUE

      IF (DEBUG) THEN
         WRITE(0, '(A,2I3)') 'MAP SIZE: ', NROWS, NCOLS
         WRITE(0, '(A)') (CINPUT(I)(1:NROWS), I = 1, NROWS)
         DO 510 I = 1, NROWS
            WRITE(0,'(80L1)') (MAP(J,I), J=1,MIN(80,NCOLS))
  510    CONTINUE
      END IF

      RESULT = 0
      DO 70 I = 1, NROWS - 1
         DO 80 J = 1, NCOLS - 1
            IF (.NOT. MAP(J, I)) GO TO 80
            DO 90 W = 1, MIN(NROWS - I, NCOLS - J)
               IF (MAP(J, I) .AND. MAP(J + W, I) .AND.
     *         MAP(J, I + W) .AND. MAP(J + W, I + W))
     *         RESULT = RESULT + 1
   90       CONTINUE
   80    CONTINUE
   70 CONTINUE

      PRINT '(I0)', RESULT

C     Part 2
      RESULT = 0
      DO 100 I = 1, NROWS - 1
         DO 110 J = 1, NCOLS - 1
            IF (.NOT. MAP(J, I)) GO TO 110
            DO 120 W = 1, MIN(NROWS - I, NCOLS - J)
               DO 130 H = 0, MIN(NROWS - I - W, J - 1)
                  IF (MAP(J, I) .AND. MAP(J + W, I + H) .AND.
     *            MAP(J - H, I + W) .AND. MAP(J + W - H, I + W + H))
     *            RESULT = RESULT + 1
  130          CONTINUE
  120       CONTINUE
  110    CONTINUE
  100 CONTINUE

      PRINT '(I0)', RESULT

      END
