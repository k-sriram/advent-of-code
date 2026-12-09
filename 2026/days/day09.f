      program day09
      implicit none
      logical debug
      parameter (debug=.false.)

      integer*8 cost
      logical is_snake

      character(160) input_line
      character board(0:141,0:141)
      integer h, w

      character aboard(0:141,0:141,1000)
      integer l
      character options(6, 1000)
      integer n_options(1000), cur_option(1000)
      integer curi(1000), curj(1000)
      integer loc(2)

      integer i

      data board /20164*'#'/
      data options /6000 * ''/
      data n_options, cur_option /1000*0, 1000*0/
      data curi, curj /1000*0, 1000*0/
      h = 0

   10 continue
         read(*, '(A)', end=20) input_line
         if (h == 0) then
            w = len_trim(input_line)
         else if (w /= len_trim(input_line)) then
            write(0, '(A)') 'ERROR: Non-rectangular grid recieved'
            stop 1
         end if
         h = h + 1
         do i = 1, w
            board(i, h) = input_line(i:i)
         end do
      go to 10
   20 continue

      if (debug) then
         call print_board(board, w, h)
      end if

      call fill_board(board, w, h)

      print '(I0)', cost(board, w, h)

      l = 1
      aboard(:,:,l) = board

      do while (l > 0)
         ! if (l>10) stop 1
         if (n_options(l) == 0) then
C           Going up
C           Find first .
            loc = findloc(aboard(:,:,l), '.')
            if (all(loc == [0, 0])) then
               if (is_snake(aboard(:,:,l),w,h)) then
                  exit
               else
                  l = l - 1
                  cycle
               end if
            end if
            curi(l) = loc(1) - 1
            curj(l) = loc(2) - 1
            call get_options(aboard(curi(l)-1:curi(l)+1,
     *         curj(l)-1:curj(l)+1,l),options(:,l), n_options(l))
            cur_option(l) = 0
         end if

         cur_option(l) = cur_option(l) + 1
         if (n_options(l) < cur_option(l)) then
            n_options(l) = 0
            l = l - 1
            cycle
         end if
         aboard(curi(l),curj(l),l) = options(cur_option(l),l)

   !       write(0, '(A,I0)') "Level: ", l
   !       write(0, '(A,I1,A,6(A,:,1X))')
   !   *      'Options(', n_options(l), '): ', options(:,l)
   !       write(0, '(A,A)') 'Current option: ', options(cur_option(l),l)
   !       write(0, '(2(A,I3))')
   !   *      'Current Location: ', curi(l), ', ', curj(l)
         ! call print_board(aboard(:, :, l), w, h)

         l = l + 1
         aboard(:,:,l) = aboard(:,:,l-1)
         call fill_board(aboard(:,:,l), w, h)

         ! write (0, '(A)') 'Fills to'
         ! call print_board(aboard(:, :, l), w, h)

      end do

      if (l > 0) then
         board(:, :) = aboard(:, :, l)
         print '(I0)', cost(board, w, h)
      end if

      end program day09

      subroutine print_board(board, w, h)
      character board(0:141,0:141)
      integer w, h
      integer i, j
      character(160) line
      do j = 0, h + 1
         do i = 0, w + 1
            line(i+1:i+1) = board(i, j)
         end do
         write(0, '(A)') line(1:h+2)
      end do
      end subroutine print_board

      integer*8 function cost(board, w, h)
      implicit none
      character board(0:141,0:141)
      integer i, j, w, h
      integer *8 posfac, base

      cost = 0

      do j = 1, h
         do i = 1, w
            posfac = 1 + 1000 * (i - 1) + (j - 1)
            select case(board(i, j))
            case ('|')
               base = 2
            case ('-')
               base = 3
            case ('F')
               base = 5
            case ('7')
               base = 7
            case ('L')
               base = 11
            case ('J')
               base = 13
            case default
               base = 0
            end select
            cost = cost + base * posfac
         end do
      end do
      end function cost

      logical function is_snake(board, w, h)
      implicit none
      character, intent(in) :: board(0:141,0:141)
      integer, intent(in) :: w, h
      character :: cboard(0:141,0:141)
      integer loc(2)
      integer i, j, dir
      character c

      cboard = board

      loc = findloc(cboard(1:w,1:h), '.')
      if (.not. all(loc == [0, 0])) then
         is_snake = .false.
         return
      end if

      dir = 3
      i = 1
      j = 1
C     Assuming top-left corner is an F
      do while (cboard(i,j) /= '#')
         if (i < 1 .or. i > w .or. j < 1 .or. j > h) then
            is_snake = .false.
            return
         end if
         c = cboard(i,j)
         cboard(i, j) = '#'
         select case(dir)
         case(1)
            select case(c)
            case ('J')
               i = i - 1
               dir = 2
            case ('|')
               j = j + 1
               dir = 1
            case ('L')
               i = i + 1
               dir = 4
            case default
               is_snake = .false.
               return
            end select
         case(2)
            select case(c)
            case ('L')
               j = j - 1
               dir = 3
            case ('-')
               i = i - 1
               dir = 2
            case ('F')
               j = j + 1
               dir = 1
            case default
               is_snake = .false.
               return
            end select
         case(3)
            select case(c)
            case ('7')
               i = i - 1
               dir = 2
            case ('|')
               j = j - 1
               dir = 3
            case ('F')
               i = i + 1
               dir = 4
            case default
               is_snake = .false.
               return
            end select
         case(4)
            select case(c)
            case ('J')
               j = j - 1
               dir = 3
            case ('-')
               i = i + 1
               dir = 4
            case ('7')
               j = j + 1
               dir = 1
            case default
               is_snake = .false.
               return
            end select
         end select
      end do

      if (count(cboard(1:w,1:h) == '#') /= w * h) then
         is_snake = .false.
         return
      end if
      is_snake = .true.
      end function is_snake


      subroutine get_options(nhbd, options, n_options)
         character nhbd(3,3)
         character options(6)
         integer n_options
         logical canI, canH, canJ, canL, can7, canF

         canI = .true.
         canH = .true.
         canJ = .true.
         canL = .true.
         can7 = .true.
         canF = .true.

         if (any(nhbd(2,1) .eq. ['#','-','J','L'])) then
            canI = .false.
            canJ = .false.
            canL = .false.
         end if
         if (any(nhbd(2,1) .eq. ['|','7','F'])) then
            canH = .false.
            can7 = .false.
            canF = .false.
         end if
         if (any(nhbd(3,2) .eq. ['#','|','F','L'])) then
            canH = .false.
            canF = .false.
            canL = .false.
         end if
         if (any(nhbd(3,2) .eq. ['-','7','J'])) then
            canI = .false.
            can7 = .false.
            canJ = .false.
         end if
         if (any(nhbd(2,3) .eq. ['#','-','F','7'])) then
            canI = .false.
            canF = .false.
            can7 = .false.
         end if
         if (any(nhbd(2,3) .eq. ['I','J','L'])) then
            canH = .false.
            canJ = .false.
            canL = .false.
         end if
         if (any(nhbd(1,2) .eq. ['#','|','7','J'])) then
            canH = .false.
            can7 = .false.
            canJ = .false.
         end if
         if (any(nhbd(1,2) .eq. ['-','F','L'])) then
            canI = .false.
            canF = .false.
            canL = .false.
         end if

         n_options = 0
         options = [' ', ' ', ' ', ' ', ' ', ' ']
         if (canI) then
            n_options = n_options + 1
            options(n_options) = '|'
         end if
         if (canH) then
            n_options = n_options + 1
            options(n_options) = '-'
         end if
         if (canF) then
            n_options = n_options + 1
            options(n_options) = 'F'
         end if
         if (can7) then
            n_options = n_options + 1
            options(n_options) = '7'
         end if
         if (canJ) then
            n_options = n_options + 1
            options(n_options) = 'J'
         end if
         if (canL) then
            n_options = n_options + 1
            options(n_options) = 'L'
         end if
      end subroutine get_options

      subroutine fill_board(board, w, h)
      implicit none

      character board(0:141,0:141)
      integer h, w

      logical new_trace
      integer passes(2), blocks(2), npasses, nblocks

      integer i, j

   10 new_trace = .false.
         do j = 1, h
            do i = 1, w
               if (board(i, j) /= '.') cycle
               nblocks = 0
               npasses = 0
               passes = [0, 0]
               blocks = [0, 0]
               if (board(i, j-1) == '#' .or. board(i, j-1) == '-' .or.
     *            board(i, j-1) == 'L' .or. board(i, j-1) == 'J') then
                  nblocks = nblocks + 1
                  blocks(nblocks) = 1
               else if (board(i, j-1) == '|' .or. board(i, j-1) == 'F'
     *            .or. board(i, j-1) == '7') then
                  npasses = npasses + 1
                  passes(npasses) = 1
               end if
               if (board(i+1, j) == '#' .or. board(i+1, j) == '|' .or.
     *            board(i+1, j) == 'L' .or. board(i+1, j) == 'F') then
                  nblocks = nblocks + 1
                  blocks(nblocks) = 2
               else if (board(i+1, j) == '-' .or. board(i+1, j) == 'J'
     *            .or. board(i+1, j) == '7') then
                  npasses = npasses + 1
                  passes(npasses) = 2
               end if
               if (board(i, j+1) == '#' .or. board(i, j+1) == '-' .or.
     *            board(i, j+1) == '7' .or. board(i, j+1) == 'F') then
                  nblocks = nblocks + 1
                  if (nblocks > 2) cycle
                  blocks(nblocks) = 3
               else if (board(i, j+1) == '|' .or. board(i, j+1) == 'J'
     *            .or. board(i, j+1) == 'L') then
                  npasses = npasses + 1
                  if (npasses > 2)  cycle
                  passes(npasses) = 3
               end if
               if (board(i-1, j) == '#' .or. board(i-1, j) == '|' .or.
     *            board(i-1, j) == 'J' .or. board(i-1, j) == '7') then
                  nblocks = nblocks + 1
                  if (nblocks > 2) cycle
                  blocks(nblocks) = 4
               else if (board(i-1, j) == '-' .or. board(i-1, j) == 'L'
     *            .or. board(i-1, j) == 'F') then
                  npasses = npasses + 1
                  if (npasses > 2)  cycle
                  passes(npasses) = 4
               end if
              if (all(passes == [1, 2]) .or. all(blocks == [3, 4])) then
                  board(i, j) = 'L'
                  new_trace = .true.
         else if (all(passes == [1, 3]) .or. all(blocks == [2, 4])) then
                  board (i, j) = '|'
                  new_trace = .true.
         else if (all(passes == [1, 4]) .or. all(blocks == [2, 3])) then
                  board (i, j) = 'J'
                  new_trace = .true.
         else if (all(passes == [2, 3]) .or. all(blocks == [1, 4])) then
                  board (i, j) = 'F'
                  new_trace = .true.
         else if (all(passes == [2, 4]) .or. all(blocks == [1, 3])) then
                  board (i, j) = '-'
                  new_trace = .true.
         else if (all(passes == [3, 4]) .or. all(blocks == [1, 2])) then
                  board (i, j) = '7'
                  new_trace = .true.
               end if
            end do
         end do
      if (new_trace) go to 10
      end subroutine fill_board
