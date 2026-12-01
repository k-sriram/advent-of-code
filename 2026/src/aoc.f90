module aoc
    use, intrinsic :: iso_fortran_env, only: int32, int64, error_unit, iostat_end, iostat_eor
    implicit none
    private
    public :: int64, text_line, read_lines, integers, split, str, argument, input_path

    ! Each line has its own length; blank lines and trailing spaces are preserved.
    type :: text_line
        character(:), allocatable :: text
    end type

    interface str
        module procedure str32, str64
    end interface

contains

    function argument(number, default) result(value)
        integer, intent(in) :: number
        character(*), intent(in), optional :: default
        character(:), allocatable :: value
        integer :: length

        call get_command_argument(number, length=length)
        allocate(character(length) :: value)
        call get_command_argument(number, value=value)
        if (length == 0 .and. present(default)) value = default
    end function

    function input_path() result(path)
        character(:), allocatable :: path
        path = argument(1)
        if (len(path) == 0) then
            write(error_unit, '(a)') 'Usage: dayNN <input-file> [1|2|both]'
            error stop 1
        end if
    end function

    function read_lines(path) result(lines)
        character(*), intent(in) :: path
        type(text_line), allocatable :: lines(:), buffer(:), grown(:)
        character(:), allocatable :: line
        character(4096) :: chunk
        character(512) :: message
        integer :: unit, status, count, used
        logical :: have_line

        open(newunit=unit, file=path, status='old', action='read', iostat=status, iomsg=message)
        if (status /= 0) then
            write(error_unit, '(a)') 'Cannot open '//path//': '//trim(message)
            error stop 1
        end if
        allocate(buffer(128))
        count = 0
        do
            line = ''
            have_line = .false.
            do
                read(unit, '(a)', advance='no', size=used, iostat=status, iomsg=message) chunk
                if (used > 0) line = line//chunk(:used)
                if (status == iostat_eor) then
                    have_line = .true.
                    exit
                else if (status == iostat_end) then
                    have_line = len(line) > 0
                    exit
                else if (status /= 0) then
                    write(error_unit, '(a)') 'Cannot read '//path//': '//trim(message)
                    error stop 1
                end if
            end do
            if (have_line) then
                if (count == size(buffer)) then
                    allocate(grown(2 * size(buffer)))
                    grown(:count) = buffer
                    call move_alloc(grown, buffer)
                end if
                count = count + 1
                buffer(count)%text = line
            end if
            if (status == iostat_end) exit
        end do
        close(unit)
        lines = buffer(:count)
    end function

    function integers(text) result(values)
        ! Extract signed decimal integer fields, e.g. 'x=-12, y=34'.
        ! A hyphen immediately before a number is a minus sign: '1-3' gives [1,-3].
        character(*), intent(in) :: text
        integer(int64), allocatable :: values(:)
        integer(int64) :: buffer(len(text))
        integer :: i, start, count, status

        i = 1
        count = 0
        do while (i <= len(text))
            if (.not. digit(text(i:i))) then
                i = i + 1
                cycle
            end if
            start = i
            if (i > 1) then
                if (text(i-1:i-1) == '-' .or. text(i-1:i-1) == '+') start = i - 1
            end if
            do while (i <= len(text))
                if (.not. digit(text(i:i))) exit
                i = i + 1
            end do
            count = count + 1
            read(text(start:i-1), *, iostat=status) buffer(count)
            if (status /= 0) then
                write(error_unit, '(a)') 'Integer outside int64 range: '//text(start:i-1)
                error stop 1
            end if
        end do
        values = buffer(:count)
    end function

    pure logical function digit(char)
        character, intent(in) :: char
        digit = char >= '0' .and. char <= '9'
    end function

    function split(text, delimiter) result(fields)
        ! Split on a literal delimiter, retaining empty fields and whitespace.
        character(*), intent(in) :: text, delimiter
        type(text_line), allocatable :: fields(:)
        integer :: start, offset, count, i

        if (len(delimiter) == 0) error stop 'split: delimiter must not be empty'
        count = 1
        start = 1
        do
            offset = index(text(start:), delimiter)
            if (offset == 0) exit
            count = count + 1
            start = start + offset - 1 + len(delimiter)
        end do
        allocate(fields(count))
        start = 1
        do i = 1, count - 1
            offset = index(text(start:), delimiter)
            fields(i)%text = text(start:start + offset - 2)
            start = start + offset - 1 + len(delimiter)
        end do
        fields(count)%text = text(start:)
    end function

    function str32(value) result(text)
        integer(int32), intent(in) :: value
        character(:), allocatable :: text
        text = str64(int(value, int64))
    end function

    function str64(value) result(text)
        integer(int64), intent(in) :: value
        character(:), allocatable :: text
        character(32) :: buffer
        write(buffer, '(i0)') value
        text = trim(buffer)
    end function

end module
