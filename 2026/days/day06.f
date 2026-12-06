      program day06

      implicit none
C     Debugging.
      logical debug
      parameter (debug = .false.)

C     Constants.
      integer mlinks, nslots
      parameter (mlinks = 2026)
      parameter (nslots = 4 * mlinks)
C     Graph storage.
      integer links(4,mlinks), degree(mlinks)

C     Reading and parsing input.
      character*80 line
      integer nchar, srcid, dstids(4)

C     Breadth-first search.
      integer queue(mlinks), qdist(mlinks)
      integer head, tail
      integer curid, nextid

C     Final result.
      integer farid, maxdst

C     Loop counters.
      integer i, j

C     Initial values.
      data links, degree /nslots*0, mlinks*0/

C
   20 continue
         read(*, '(A)', end=30) line
         nchar = index(line // ' ', ' ')
         call readln(line, nchar, srcid, dstids)
C     Naive implementation assumes each link is described only once.
         do 10 j = 1, 4
            if (dstids(j) .eq. 0) go to 20
            degree(srcid) = degree(srcid) + 1
            links(degree(srcid),srcid) = dstids(j)
            degree(dstids(j)) = degree(dstids(j)) + 1
            links(degree(dstids(j)), dstids(j)) = srcid
   10    continue
      go to 20
   30 continue

      if (debug) then
         write(0, '(A)') 'Graph:'
         do 110 i = 1, mlinks
            if (degree(i) .eq. 0) go to 110
            write(0, '(I4,A,4I5)') i, ' <-> ',
     *         (links(j,i), j = 1, degree(i))
  110 continue
      end if

      tail = 0
      do 40 i = 1, mlinks
         if (degree(i) .eq. 2) then
            tail = tail + 1
            queue(tail) = i
            qdist(tail) = 0
         end if
   40 continue

      if (debug) then
         write(0, '(A)') 'Corners:'
         do 120 i = 1, tail
            write(0, '(I4,A,I3)') queue(i), ' @ ', qdist(i)
  120    continue
         write(0, '(A)') 'BFS:'
      end if

      head = 0
   50 head = head + 1
         curid = queue(head)
         do 70 i = 1, degree(curid)
            nextid = links(i,curid)
            do 60 j = 1, tail
               if (queue(j) .eq. nextid) go to 70
   60       continue
            if (debug) then
               write(0, '(I4,A,I4,A,I3)') curid, ' -> ',nextid, ' @ ',
     *           qdist(head) + 1
            end if
            tail = tail + 1
            queue(tail) = nextid
            qdist(tail) = qdist(head) + 1
   70    continue
      if (head .lt. tail) go to 50

      maxdst = qdist(1)
      farid = queue(1)
      do 80 i = 2, tail
         if (qdist(i) .gt. maxdst) then
            farid = queue(i)
            maxdst = qdist(i)
         end if
   80 continue

      print '(I0)', farid

      end

      subroutine readln(s, len, srcid, dstids)
      implicit none
      integer len, srcid, dstids(4), idash, i, ncomma
      character*(len) s

      idash = index(s, '-')
      read(s(1:idash-1), *) srcid

      ncomma = 0
      do 10 i = 1, len
         if (s(i:i) .eq. ',') ncomma = ncomma + 1
   10 continue

      read(s(idash+1:len), *) dstids(1:ncomma+1)

      if (ncomma .lt. 3) then
         do 20 i = ncomma + 2, 4
            dstids(i) = 0
   20    continue
      end if
      end


