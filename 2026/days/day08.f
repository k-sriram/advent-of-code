      PROGRAM DAY08
      IMPLICIT NONE
      LOGICAL DEBUG
      PARAMETER (DEBUG = .FALSE.)

      CHARACTER(16) CPASS

      CHARACTER(16) PROMPT, SEED
      INTEGER START, LENGTH
      CHARACTER(16) PASS
      INTEGER*8 EXSTRT
      PARAMETER (EXSTRT = 100000000000000_8)

      READ(*, '(A6,A)') PROMPT, SEED
      READ(*, '(A16,I4)') PROMPT, START
      READ(*, '(A17,I2)') PROMPT, LENGTH

      IF (DEBUG) THEN
         WRITE(0, *) 'Input read:'
         WRITE(0, *) TRIM(SEED), START, LENGTH
      END IF

      PASS = CPASS(SEED, INT(START, KIND=8), LENGTH)

      PRINT '(A)', PASS(1:LENGTH)

      PASS = CPASS(SEED, EXSTRT + START , LENGTH)

      PRINT '(A)', PASS(1:LENGTH)

      END

      CHARACTER(16) FUNCTION CPASS (SEED, START, LENGTH)
      IMPLICIT NONE
      CHARACTER(16) SEED
      INTEGER*8 START, N, I, J
      INTEGER LENGTH, K, M

      M = LEN_TRIM(SEED)
      CPASS = ''

      DO K = 1, LENGTH
         I = START + K - 1
         DO WHILE (I > M)
            N = INT(SQRT(2.0_8 * REAL(I - M, KIND=8)),KIND=8) - 1
            DO WHILE (I > M + N * (N + 1) / 2)
               N = N + 1
            END DO
            J = I - M - (N * (N - 1)) / 2
            I = 2 * N - J
         END DO
         CPASS(K:K) = SEED(I:I)
      END DO
      END FUNCTION CPASS