      program day11
         implicit none
         logical, parameter :: debug = .false.

         integer, parameter :: op_add = 1, op_sub = -1
         integer, parameter :: cond_none = 0, cond_lt = -1, cond_gt = 1

         type :: instruction
            integer :: op, cond
            integer(kind=8) :: val, cval
         end type instruction

         type(instruction), dimension(200) :: prog
         integer :: n_ins

         integer(kind=8), parameter :: seed = 2026

         call main()

      contains


      subroutine main()
         integer(kind=8) :: acc
         integer :: i_ins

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
      end subroutine main


      subroutine process(ins, acc)
         type(instruction), intent(in) :: ins
         integer(kind=8), intent(inout) :: acc

         if (ins%cond /= cond_none .and.
     *      (ins%cval - acc) * ins%cond >= 0) return
         acc = ins%val + acc * ins%op
      end subroutine process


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
            read(line(comp_idx+2:), *) parse_line%cval
         end if
      end function parse_line
      end program day11
