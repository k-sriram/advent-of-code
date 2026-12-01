program test_aoc
    use aoc
    implicit none
    type(text_line), allocatable :: lines(:), fields(:)
    integer(int64), allocatable :: nums(:)
    integer :: unit, i
    character(*), parameter :: file = 'build/helper-test-input.txt'

    ! More than 128 lines exercises buffer growth; a long record crosses read chunks.
    open(newunit=unit, file=file, status='replace', access='stream', form='unformatted')
    write(unit) 'alpha  '//achar(13)//achar(10)//achar(13)//achar(10)
    write(unit) repeat('x', 10000)//achar(10)
    do i = 1, 130
        write(unit) 'line'//achar(10)
    end do
    write(unit) 'last' ! No final newline.
    close(unit)
    lines = read_lines(file)
    call check(size(lines) == 134, 'line count including blanks and final unterminated line')
    call check(lines(1)%text == 'alpha  ' .and. len(lines(1)%text) == 7, 'CRLF and trailing spaces')
    call check(len(lines(2)%text) == 0, 'blank line')
    call check(len(lines(3)%text) == 10000, 'long line')
    call check(lines(134)%text == 'last', 'last line')

    open(newunit=unit, file=file, status='replace')
    close(unit)
    lines = read_lines(file)
    call check(size(lines) == 0, 'empty file')
    open(newunit=unit, file=file, status='old')
    close(unit, status='delete')

    nums = integers('x=-12, y=+34; count=5000000000')
    call check(size(nums) == 3, 'integer count')
    call check(all(nums == [-12_int64, 34_int64, 5000000000_int64]), 'signed int64 values')
    nums = integers('no numbers +-')
    call check(size(nums) == 0, 'no integers')
    nums = integers('-9223372036854775808 9223372036854775807')
    call check(nums(1) == -huge(0_int64) - 1_int64 .and. nums(2) == huge(0_int64), 'int64 boundaries')

    fields = split('a::::b::', '::')
    call check(size(fields) == 4, 'multicharacter delimiter')
    call check(fields(1)%text == 'a' .and. fields(3)%text == 'b', 'split values')
    call check(len(fields(2)%text) == 0 .and. len(fields(4)%text) == 0, 'empty split fields')
    fields = split('', ',')
    call check(size(fields) == 1 .and. len(fields(1)%text) == 0, 'split empty text')
    call check(str(42) == '42', 'default integer formatting')
    call check(str(-5000000000_int64) == '-5000000000', 'int64 formatting')
    print '(a)', 'All Fortran helper checks passed.'

contains
    subroutine check(condition, label)
        logical, intent(in) :: condition
        character(*), intent(in) :: label
        if (.not. condition) then
            print '(a)', 'FAIL: '//label
            error stop 1
        end if
    end subroutine
end program
