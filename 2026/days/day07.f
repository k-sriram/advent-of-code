      program day07
      use stdlib_sorting, only: ord_sort
      implicit none

C     Debugging flag
      logical debug
      parameter (debug = .false.)

C     Constants
      integer max_lines
      parameter (max_lines = 1000)
C     stmt_type enum
      integer st_absolute, st_relative, st_between, st_impossible
      parameter (st_absolute = 1, st_relative = 2, st_between = 3,
     *   st_impossible = 4)

C     Input variables
      character(80) input_lines(max_lines)
      integer num_lines

C     Data
      character(6) labels(max_lines)
      integer stmt_type(max_lines)
      integer x (max_lines), y(max_lines)
      integer id1(max_lines), id2(max_lines)

C     DFS
      integer stack(max_lines)
      integer top

C     Flags
      logical labels_set

C     Temporary variables
      integer cidx, cidx2, id, shovel_id
      character(6) label

C     Loop counters
      integer i

C     Initialization
      data labels_set /.false./
      data stmt_type /max_lines*0/

C     Main program
      if (debug) write(0, '(A)') 'Debugging is enabled.'

C     Read input lines
      num_lines = 0
      do i = 1, max_lines
         read(*, '(A)', end=10) input_lines(i)
         num_lines = num_lines + 1
      end do
   10 continue
      if (debug) write(0, '(A,I4)') 'Total lines read: ', num_lines

      do i = 1, num_lines
         cidx = index(input_lines(i) // ' ', ' ')
         labels(i) = input_lines(i)(1:cidx-1)
      end do

      call ord_sort(labels(1:num_lines))
      labels_set = .true.

      if (debug) then
         write(0, '(A)') 'Labels read:'
         do i = 1, num_lines
            write(0, '(3A)') '`', labels(i), '`'
         end do
      end if

C     Process each input line
      do i = 1, num_lines
         if (debug) write(0, '(3A)') 'Processing line: `',
     *      trim(input_lines(i)), '`'

         cidx = index(input_lines(i) // ' ', ' ')
         label = input_lines(i)(1:cidx-1)
         id = get_label_index(label)
         if (id == 0) then
            write(0, '(2A)') 'Error: Label not found in labels array.',
     *         label
            stop 1
         end if
         if (stmt_type(id) /= 0) then
            if (debug) then
               write(0, '(2A)') 'Info: Duplicate label found in input.',
     *            label
            end if
         end if

         if (input_lines(i)(cidx+4:cidx+5) == 'at') then
            stmt_type(id) = st_absolute
            read(input_lines(i)(cidx+7:), *) x(id), y(id)
            if (debug) then
               write(0, '(A6,A,I6,A,I6)') labels(id), '-> abs: ',
     *            x(id), ', ', y(id)
            end if
         else if (input_lines(i)(cidx+4:cidx+5) == 'be') then
            stmt_type(id) = st_between
            cidx2 = index(input_lines(i), ' and ')
            read(input_lines(i)(cidx+12:cidx2-1), *) label
            id1(id) = get_label_index(label)
            read(input_lines(i)(cidx2+5:), *) label
            id2(id) = get_label_index(label)
            if (id1(id) == 0 .or. id2(id) == 0) then
               stmt_type(id) = st_impossible
            end if
            if (debug) then
               write(0, '(A6,A,I6,A,I6,A,I6,A,I6)') labels(id),
     *         '-> bet: ', id1(id), ', ', id2(id)
            end if
         else
            stmt_type(id) = st_relative
            cidx2 = index(input_lines(i), ' from ')
            read(input_lines(i)(cidx+4:cidx2-1), *) x(id), y(id)
            read(input_lines(i)(cidx2+6:), *) label
            id1(id) = get_label_index(label)
            if (id1(id) == 0) then
               stmt_type(id) = st_impossible
            end if
            if (debug) then
               write(0, '(A6,A,I6,A,I6,A,I6)') labels(id),
     *         '-> rel: ', x(id), ', ', y(id), ' from ', id1(id)
            end if
         end if
      end do

C     Start a depth-first search for the shovel.
      top = 1
      shovel_id = get_label_index('SHOVEL')
      stack(top) = shovel_id
      call dfs()

      if (stmt_type(shovel_id) == st_absolute) then
         print '(I0,A,I0)', x(shovel_id), ',', y(shovel_id)
      else
         print '(A)', 'SHOVEL position is impossible to determine.'
      end if

      contains

      subroutine dfs()
      implicit none
      integer id, next_id, next_id2
   10 continue
      id = stack(top)
      select case (stmt_type(id))
      case (st_impossible)
         top = top - 1
      case (st_absolute)
         top = top - 1
      case (st_relative)
         next_id = id1(id)
         if (stmt_type(next_id) == st_impossible) then
            stmt_type(id) = st_impossible
            top = top - 1
         else if (stmt_type(next_id) == st_absolute) then
            x(id) = x(next_id) + x(id)
            y(id) = y(next_id) + y(id)
            stmt_type(id) = st_absolute
            if (debug) then
               write(0, '(A6,A,I6,A,I6)') labels(id),
     *            'is at ', x(id), ', ', y(id)
            end if
            top = top - 1
         else
            stack(top + 1) = next_id
            top = top + 1
         end if
      case (st_between)
         next_id = id1(id)
         next_id2 = id2(id)
         if (stmt_type(next_id) == st_impossible .or.
     *        stmt_type(next_id2) == st_impossible) then
            stmt_type(id) = st_impossible
            top = top - 1
         else if (stmt_type(next_id) == st_absolute .and.
     *        stmt_type(next_id2) == st_absolute) then
            x(id) = (x(next_id) + x(next_id2)) / 2
            y(id) = (y(next_id) + y(next_id2)) / 2
            stmt_type(id) = st_absolute
            if (debug) then
               write(0, '(A6,A,I6,A,I6)') labels(id),
     *            'is at ', x(id), ', ', y(id)
            end if
            top = top - 1
         else if (stmt_type(next_id) == st_absolute) then
            stack(top + 1) = next_id2
            top = top + 1
         else 
            stack(top + 1) = next_id
            top = top + 1
         end if
      end select
      if (top >= 1) go to 10
      end subroutine dfs

      integer function get_label_index(label)
      implicit none
      character(6) label
      integer low, high, mid

      if (.not. labels_set) then
         write(0, '(A)')
     *   'Error: Labels not set before calling get_label_index.'
         stop 1
      end if

C     Search for the label in the labels array. Labels are sorted, so
C     we can use a binary search for efficiency.
      low = 1
      high = num_lines
      do while (low <= high)
         mid = (low + high) / 2
         if (labels(mid) == label) then
            get_label_index = mid
            return
         else if (labels(mid) < label) then
            low = mid + 1
         else
            high = mid - 1
         end if
      end do
      get_label_index = 0
      end function get_label_index

      end program day07