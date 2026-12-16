      program day11
         implicit none
         logical, parameter :: debug = .false.

         integer, parameter :: max_ins = 200
         integer, parameter :: max_ints = max_ins * 3
         integer, parameter :: max_limits = max_ints * 2
         integer, parameter :: op_add = 1, op_sub = -1
         integer, parameter :: cond_none = 0, cond_lt = -1, cond_gt = 1
         integer(kind=8), parameter ::
     *      inf_minus = -huge(0_8),
     *      inf_plus = huge(0_8) - 1

         type :: instruction
            integer :: op, cond
            integer(kind=8) :: val, cval
         end type instruction

         type :: interval
            integer(kind=8) :: low, high, count
         end type interval

         type(instruction), dimension(max_ins) :: prog
         integer :: n_ins

         integer(kind=8), parameter :: seed = 2026

         call main()

      contains


      subroutine main()
         integer(kind=8) :: acc
         integer :: i_ins, i_int
         type(interval), dimension(max_ints) :: ints
         integer :: n_ints, n_int_outs
         type(interval), dimension(2) :: int_outs


         call read_input()

         acc = seed
         do i_ins = 1, n_ins
            call process(prog(i_ins), acc)
            if (debug) then
               write(0, *) prog(i_ins)
               write(0, '(I0)') acc
            end if
         end do

         print '(I0)', acc

         ints(1) = interval(inf_minus, inf_plus, 1)
         n_ints = 1
         do i_ins = 1, n_ins
            if (debug) then
               write(0, *) 'Instruction: ', i_ins
               write(0, *) prog(i_ins)
               write(0, *) 'No. of Intervals: ', n_ints
            end if
            do i_int = 1, n_ints
               if (debug) write(0, *) ints(i_int)
               call process_interval(prog(i_ins), ints(i_int),
     *            int_outs, n_int_outs)
               if (n_int_outs < 1) stop 1
               ints(i_int) = int_outs(1)
               if (n_int_outs == 2) then
                  n_ints = n_ints + 1
                  ints(n_ints) = int_outs(2)
               end if
            end do
            call normalize_intervals(ints, n_ints)
         end do

         do i_int = 1, n_ints
            if (ints(i_int)%low <= seed .and. ints(i_int)%high >= seed)
     *         then
               print '(I0)', ints(i_int)%count
               exit
            end if
         end do
         if (i_int > n_ints) print '(I0)', 0


      end subroutine main


      subroutine process(ins, acc)
         type(instruction), intent(in) :: ins
         integer(kind=8), intent(inout) :: acc

         if (ins%cond /= cond_none .and.
     *      (ins%cval - acc) * ins%cond >= 0) return
         acc = ins%val + acc * ins%op
      end subroutine process


      subroutine process_interval(ins, int_in, int_outs, n_int_outs)
         type(instruction), intent(in) :: ins
         type(interval), intent(in) :: int_in
         type(interval), dimension(2), intent(out) :: int_outs
         integer, intent(out) :: n_int_outs
         integer(kind=8) :: ua, ub, ca, cb, old_ca

         select case(ins%cond)
         case (cond_none)
            ca = int_in%low
            cb = int_in%high
            ua = 1
            ub = 0
         case (cond_gt)
            ca = max(int_in%low, ins%cval + 1)
            cb = int_in%high
            ua = int_in%low
            ub = min(int_in%high, ins%cval)
         case (cond_lt)
            ca = int_in%low
            cb = min(int_in%high, ins%cval - 1)
            ua = max(int_in%low, ins%cval)
            ub = int_in%high
         case default
            write(0, *) 'Error: Incorrect condition code'
            stop 1
         end select
         if (ins%op == op_add) then
            if (ca /= inf_minus) ca = ca + ins%val
            if (cb /= inf_plus) cb = cb + ins%val
         else 
            old_ca = ca
            if (cb /= inf_plus) then
               ca = ins%val - cb
            else
               ca = inf_minus
            end if
            if (old_ca /= inf_minus) then
               cb = ins%val - old_ca
            else
               cb = inf_plus
            end if
         end if


         n_int_outs = 0
         if (cb >= ca) then
            n_int_outs = n_int_outs + 1
            int_outs(n_int_outs) = interval(ca, cb, int_in%count)
         end if
         if (ub >= ua) then
            n_int_outs = n_int_outs + 1
            int_outs(n_int_outs) = interval(ua, ub, int_in%count)
         end if
      end subroutine process_interval


      subroutine normalize_intervals(ints, n_ints)
         use stdlib_sorting, only: sort_adjoint
         type(interval), dimension(max_ints), intent(inout) :: ints
         integer, intent(inout) :: n_ints
         integer(kind=8), dimension(max_limits) :: limits, counts
         integer(kind=8) :: ccount, left
         integer :: i, j, n_limits

C        Convert intervals to edges
         do i = 1, n_ints
            limits(2 * i - 1) = ints(i)%low
            counts(2 * i - 1) = ints(i)%count
            limits(2 * i) = ints(i)%high + 1
            counts(2 * i) = -ints(i)%count
         end do

         n_limits = 2 * n_ints
C        Sort the edges
         call sort_adjoint(limits(1:n_limits), counts(1:n_limits))
C        Remove duplicates
         do i = n_limits, 2, -1
            if (limits(i) == limits(i-1)) then
               counts(i - 1) = counts(i - 1) + counts(i)
               counts(i) = 0
            end if
         end do
         j = 0
         do i = 1, n_limits
            if (counts(i) /= 0) then
               j = j + 1
               counts(j) = counts(i)
               limits(j) = limits(i)
            end if
         end do
         n_limits = j

         ccount = counts(1)
         left = limits(1)
         n_ints = 0
         do i = 2, n_limits
            n_ints = n_ints + 1
            ints(n_ints) = interval(left, limits(i) - 1, ccount)
            ccount = ccount + counts(i)
            left = limits(i)
         end do
      end subroutine normalize_intervals


      subroutine read_input()
         character(len=80) :: input_line
         integer :: ios

         n_ins = 0
         do
            read(*, '(A)', iostat=ios) input_line
            if (ios < 0) exit

            n_ins = n_ins + 1
            prog(n_ins) = parse_line(input_line)
         end do
      end subroutine read_input


      type(instruction) function parse_line(line)
         character(len=80), intent(in) :: line
         integer :: comp_idx

         parse_line = instruction(0, 0, 0, 0)

         parse_line%op = merge(op_add, op_sub, line(7:9) == 'acc')
         comp_idx = index(line, '<')
         if (comp_idx == 0) then
            comp_idx = index(line, '>')
            if (comp_idx == 0) then
               parse_line%cond = cond_none
            else
               parse_line%cond = cond_gt
            end if
         else
            parse_line%cond = cond_lt
         end if
         if (parse_line%op == op_add) then
            read(line(13:), *) parse_line%val
         else
            read(line(7:), *) parse_line%val
         end if
         if (parse_line%cond /= cond_none) then
            read(line(comp_idx + 2:), *) parse_line%cval
         end if
      end function parse_line
      end program day11
