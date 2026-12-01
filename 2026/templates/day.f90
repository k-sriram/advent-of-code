program day@DAY@
    use aoc, only: int64, text_line, read_lines, input_path, argument, integers, split, str
    implicit none
    type(text_line), allocatable :: lines(:)
    character(:), allocatable :: part, answer

    lines = read_lines(input_path())
    part = argument(2, 'both')
    if (part == '1' .or. part == 'both') then
        answer = part1(lines)
        print '(a)', 'Part 1: '//answer
    end if
    if (part == '2' .or. part == 'both') then
        answer = part2(lines)
        print '(a)', 'Part 2: '//answer
    end if

contains

    function part1(input) result(answer)
        type(text_line), intent(in) :: input(:)
        character(:), allocatable :: answer
        ! input(i)%text is the ith line; integers(input(i)%text) parses int64 fields.
        ! Use integer(int64) for puzzle arithmetic and str(value) for numeric answers.
        answer = 'TODO'
    end function

    function part2(input) result(answer)
        type(text_line), intent(in) :: input(:)
        character(:), allocatable :: answer
        answer = 'TODO'
    end function

end program
