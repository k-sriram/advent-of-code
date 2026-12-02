      PROGRAM DAY01
      LOGICAL DEBUG
      PARAMETER (DEBUG = .FALSE.)

      INTEGER MAX_ID
      PARAMETER (MAX_ID = 999)
      INTEGER ID
      INTEGER COUNTS(MAX_ID)
      INTEGER GIZMOID, CONTRAPTIONID, APPARATUSID
      INTEGER GIZMOCOUNT, CONTRAPTIONCOUNT, APPARATUSCOUNT
      INTEGER THINGAMABOBID, THINGAMAJIGID, SCREWID
      INTEGER THINGAMABOBCOUNT, THINGAMAJIGCOUNT, SCREWCOUNT
      INTEGER*8 RESULT_PARTONE, RESULT_PARTTWO
      DATA COUNTS /MAX_ID*0/
      DATA GIZMOID, CONTRAPTIONID, APPARATUSID /0, 0, 0/
      DATA GIZMOCOUNT, CONTRAPTIONCOUNT, APPARATUSCOUNT /0, 0, 0/
      DATA THINGAMABOBID, THINGAMAJIGID, SCREWID /0, 0, 0/
      DATA THINGAMABOBCOUNT, THINGAMAJIGCOUNT, SCREWCOUNT /0, 0, 0/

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
      PRINT '(I0)', RESULT_PARTONE

C     Part 2
      IF (DEBUG) THEN
         WRITE(0, '(A)') '------'
         WRITE(0, '(A)') 'Part 2'
         WRITE(0, '(A)') '------'
      END IF
C     Track the bottom three values and their counts.
      DO 40 ID = 1, MAX_ID
         IF (COUNTS(ID) .EQ. 0) CYCLE
         IF ((THINGAMABOBID .EQ. 0) .OR. 
     *   (COUNTS(ID) .LT. THINGAMABOBCOUNT)) THEN
            SCREWID = THINGAMAJIGID
            SCREWCOUNT = THINGAMAJIGCOUNT
            THINGAMAJIGID = THINGAMABOBID
            THINGAMAJIGCOUNT = THINGAMABOBCOUNT
            THINGAMABOBID = ID
            THINGAMABOBCOUNT = COUNTS(ID)
            IF (DEBUG) THEN
               WRITE(0, '(A, I5, A, I5)') 'New Thingamabob: ',
     *            THINGAMABOBID, ' Count: ', THINGAMABOBCOUNT
            END IF
         ELSE IF ((THINGAMAJIGID .EQ. 0) .OR. 
     *      (COUNTS(ID) .LT. THINGAMAJIGCOUNT)) THEN
            SCREWID = THINGAMAJIGID
            SCREWCOUNT = THINGAMAJIGCOUNT
            THINGAMAJIGID = ID
            THINGAMAJIGCOUNT = COUNTS(ID)
            IF (DEBUG) THEN
               WRITE(0, '(A, I5, A, I5)') 'New Thingamajig: ',
     *            THINGAMAJIGID, ' Count: ', THINGAMAJIGCOUNT
            END IF
         ELSE IF ((SCREWID .EQ. 0) .OR. 
     *      (COUNTS(ID) .LT. SCREWCOUNT)) THEN
            SCREWID = ID
            SCREWCOUNT = COUNTS(ID)
            IF (DEBUG) THEN
               WRITE(0, '(A, I5, A, I5)') 'New Screw      : ',
     *            SCREWID, ' Count: ', SCREWCOUNT
            END IF
         END IF
   40 CONTINUE

C     Print the top three values and their counts.
      IF (DEBUG) THEN
         WRITE(0, '(A, I5, A, I5)') 'Thingamabob: ', THINGAMABOBID,
     *      ' Count: ', THINGAMABOBCOUNT
         WRITE(0, '(A, I5, A, I5)') 'Thingamajig: ', THINGAMAJIGID,
     *      ' Count: ', THINGAMAJIGCOUNT
         WRITE(0, '(A, I5, A, I5)') 'Screw      : ', SCREWID,
     *      ' Count: ', SCREWCOUNT
      END IF

      RESULT_PARTTWO = THINGAMABOBID * THINGAMAJIGID * SCREWID
      PRINT '(I0)', RESULT_PARTTWO

      END
