      program day06

      implicit none
C     Debugging.
      logical debug
      parameter (debug = .false.)

C     Constants.
      integer mlinks, nslots, nslotc
      parameter (mlinks = 2026)
      parameter (nslots = 4 * mlinks)
      parameter (nslotc = 2 * mlinks)
C     Graph storage.
      integer links(4,mlinks), degree(mlinks), nnodes

C     Reading and parsing input.
      character*80 line
      integer nchar, srcid, dstids(4)

C     Breadth-first search.
      integer queue(mlinks), qdist(mlinks)
      integer tail

C     Corner information
      integer corid(4), cordst(mlinks, 2), c1id, c2id

C     Coordinates
      integer x1, x2, x3, y1, y2, y3, tx1, tx2, tx3, ty1, ty2, ty3
      integer finid, trans, cx, cy

C     Final result.
      integer farid, maxdst

C     Loop counters.
      integer i, j, k

C     Initial values.
      data links, degree /nslots*0, mlinks*0/
      data cordst /nslotc*0/

C
   20 continue
         read(*, '(A)', end=30) line
         nchar = index(line // ' ', ' ')
         call readln(line, nchar, srcid, dstids)
         do 10 j = 1, 4
            if (dstids(j) .eq. 0) go to 20
C           Check if the link already exists
            do 15 k = 1, degree(srcid)
               if (links(k, srcid) .eq. dstids(j)) go to 10
   15       continue
            degree(srcid) = degree(srcid) + 1
            links(degree(srcid),srcid) = dstids(j)
            degree(dstids(j)) = degree(dstids(j)) + 1
            links(degree(dstids(j)), dstids(j)) = srcid
   10    continue
      go to 20
   30 continue

      j = 0
      if (debug) write(0, '(A)') 'Graph:'
      do 110 i = 1, mlinks
         if (degree(i) .eq. 0) go to 110
         j = j + 1
         if (debug) then
            write(0, '(I4,A,4I5)') i, ' <-> ',
     *         (links(k,i), k = 1, degree(i))
         end if
  110 continue
      nnodes = j
      if (debug) write(0, '(A,I4)') 'Number of Nodes: ', nnodes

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

      call bfs()

      maxdst = qdist(1)
      farid = queue(1)
      do 50 i = 2, tail
         if (qdist(i) .gt. maxdst) then
            farid = queue(i)
            maxdst = qdist(i)
         end if
   50 continue

      print '(I0)', farid

C     Part 2
      if (debug) write(0, '(A)') 'Part 2:'

      if (nnodes .le. 100) then
C     Example case
      if (debug) write(0, '(A)') 'Example case detected'
         x1 = 11
         x2 = 10
         x3 = 12
         y1 = 20
         y2 = 22
         y3 = 20
         finid = 7
      else
C     Real case
      if (debug) write(0, '(A)') 'Real case detected'
         x1 = 47
         x2 = 29
         x3 = 56
         y1 = 30
         y2 = 59
         y3 = 35
         finid = 2026
      end if


      j = 0
      do i = 1, mlinks
         if (degree(i) .eq. 2) then
            j = j + 1
            corid(j) = i
         end if
      end do

      if (debug) write(0, '(A,4I5)') 'Corners:', (corid(i), i = 1, j)
      c1id = corid(1)
      if (debug) write(0, '(A,I4)') 'C1: ', c1id

      queue(1) = c1id
      qdist(1) = 0
      tail = 1
      if (debug) write(0, '(A,I4,A)') 'BFS from ', c1id, ':'
      call bfs()
      do i = 1, tail
         cordst(queue(i),1) = qdist(i)
      end do

      if (cordst(corid(2),1) .le. cordst(corid(3),1)) then
         c2id = corid(2)
      else
         c2id = corid(3)
      end if
      if (debug) write(0, '(A,I4)') 'C2: ', c2id

      queue(1) = c2id
      qdist(1) = 0
      tail = 1
      if (debug) write(0, '(A,I4,A)') 'BFS from ', c2id, ':'
      call bfs()
      do i = 1, tail
         cordst(queue(i),2) = qdist(i)
      end do

      if (debug) then
         write(0, *) 'Coordinate differences expected for 1-2, 1-3'
         write(0, *) x1 - x2, y1 - y2, x1 - x3, y1 - y3
      end if
      do trans = 1, 8
         call coord(1, trans, 0, 0, tx1, ty1)
         call coord(2, trans, 0, 0, tx2, ty2)
         call coord(3, trans, 0, 0, tx3, ty3)
         if (debug) write(0, *) tx1 - tx2, ty1 - ty2, tx1 - tx3,
     *      ty1 - ty3, trans
         if (tx1 - tx2 == x1 - x2 .and. ty1 - ty2 == y1 - y2 .and.
     *       tx1 - tx3 == x1 - x3 .and. ty1 - ty3 == y1 - y3) then
            if (debug) write(0, *) 'Transformation found: ', trans
            exit
         end if
      end do
      if (trans .gt. 8) then
         write(0, '(A)') 'No transformation found'
         stop 1
      end if
      cx = x1 - tx1
      cy = y1 - ty1
      if (debug) then
         write(0, '(A,I4,A,I4)') 'Translation: ', cx, ', ', cy
         call coord(1, trans, cx, cy, tx1, ty1)
         write(0, '(A,I4,A,I4)') 'C1: ', tx1, ', ', ty1
      end if

      call coord(finid, trans, cx, cy, tx1, ty1)
      print '(I0,A,I0)', tx1, ',', ty1

      contains

      subroutine bfs()
      implicit none
      integer head, curid, nextid
      integer i, j

      head = 0
   10 head = head + 1
         curid = queue(head)
         do 30 i = 1, degree(curid)
            nextid = links(i,curid)
            do 20 j = 1, tail
               if (queue(j) .eq. nextid) go to 30
   20       continue
            if (debug) then
               write(0, '(I4,A,I4,A,I3)') curid, ' -> ',nextid, ' @ ',
     *           qdist(head) + 1
            end if
            tail = tail + 1
            queue(tail) = nextid
            qdist(tail) = qdist(head) + 1
   30    continue
      if (head .lt. tail) go to 10
      end subroutine bfs

      subroutine coord(id, trans, cx, cy, x, y)
      implicit none
      integer id, trans, cx, cy, x, y

      if (trans < 5) then
C     Avoid negative truncation by adding 2 * mlinks to the sum before
C     dividing by 2.
         x = (cordst(id, 1) + cordst(id, 2) + 2 * mlinks) / 2 - mlinks
         y = (cordst(id, 1) - cordst(id, 2) + 2 * mlinks) / 2 - mlinks
      else
         x = (cordst(id, 1) - cordst(id, 2) + 2 * mlinks) / 2 - mlinks
         y = (cordst(id, 1) + cordst(id, 2) + 2 * mlinks) / 2 - mlinks
      end if

      if (mod(trans, 2) == 1) x = -x
      if (mod(trans/2, 2) == 1) y = -y

      x = x + cx
      y = y + cy
      end subroutine coord

      end program day06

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
