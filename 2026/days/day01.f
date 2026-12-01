      PROGRAM DAY01
      LOGICAL DEBUG
      PARAMETER (DEBUG = .FALSE.)

      INTEGER MAX_ID
      PARAMETER (MAX_ID = 999)
      INTEGER ID
      INTEGER COUNTS(MAX_ID)
      INTEGER GIZMOID, CONTRAPTIONID, APPARATUSID
      INTEGER GIZMOCOUNT, CONTRAPTIONCOUNT, APPARATUSCOUNT
      INTEGER*8 RESULT_PARTONE
      DATA COUNTS /MAX_ID*0/
      DATA GIZMOID, CONTRAPTIONID, APPARATUSID /0, 0, 0/
      DATA GIZMOCOUNT, CONTRAPTIONCOUNT, APPARATUSCOUNT /0, 0, 0/

C     Read the input file and count each value. To do that we use an
C     array of counts.
   10 READ(*, *, END=20) ID
         IF ((ID .GT. 0) .AND. (ID .LE. MAX_ID)) THEN
            COUNTS(ID) = COUNTS(ID) + 1
         END IF
         GO TO 10
   20 CONTINUE

      IF (DEBUG) THEN
         DO 25 ID = 1, MAX_ID
            IF (COUNTS(ID) .GT. 0) THEN
               WRITE(0, '(A, I5, A, I5)') 'ID: ', ID,
     *            ' Count: ', COUNTS(ID)
            END IF
   25    CONTINUE
      END IF

C     Track the top three values and their counts.
      DO 30 ID = 1, MAX_ID
         IF (COUNTS(ID) .GT. GIZMOCOUNT) THEN
            APPARATUSID = CONTRAPTIONID
            APPARATUSCOUNT = CONTRAPTIONCOUNT
            CONTRAPTIONID = GIZMOID
            CONTRAPTIONCOUNT = GIZMOCOUNT
            GIZMOID = ID
            GIZMOCOUNT = COUNTS(ID)
            IF (DEBUG) THEN
               WRITE(0, '(A, I5, A, I5)') 'New Gizmo      : ', GIZMOID,
     *            ' Count: ', GIZMOCOUNT
            END IF
         ELSE IF (COUNTS(ID) .GT. CONTRAPTIONCOUNT) THEN
            APPARATUSID = CONTRAPTIONID
            APPARATUSCOUNT = CONTRAPTIONCOUNT
            CONTRAPTIONID = ID
            CONTRAPTIONCOUNT = COUNTS(ID)
            IF (DEBUG) THEN
               WRITE(0, '(A, I5, A, I5)') 'New Contraption: ',
     *            CONTRAPTIONID, ' Count: ', CONTRAPTIONCOUNT
            END IF
         ELSE IF (COUNTS(ID) .GT. APPARATUSCOUNT) THEN
            APPARATUSID = ID
            APPARATUSCOUNT = COUNTS(ID)
            IF (DEBUG) THEN
               WRITE(0, '(A, I5, A, I5)') 'New Apparatus  : ',
     *            APPARATUSID, ' Count: ', APPARATUSCOUNT
            END IF
         END IF
   30 CONTINUE

C     Print the top three values and their counts.
      IF (DEBUG) THEN
         WRITE(0, '(A, I5, A, I5)') '      Gizmo: ', GIZMOID,
     *      ' Count: ', GIZMOCOUNT
         WRITE(0, '(A, I5, A, I5)') 'Contraption: ', CONTRAPTIONID,
     *      ' Count: ', CONTRAPTIONCOUNT
         WRITE(0, '(A, I5, A, I5)') '  Apparatus: ', APPARATUSID,
     *      ' Count: ', APPARATUSCOUNT
      END IF

      RESULT_PARTONE = GIZMOID * CONTRAPTIONID * APPARATUSID
      PRINT *, RESULT_PARTONE
      END
