      program day05
      implicit none

      integer process
      character(80) input
      character(6) cbtn(10), obtn(3)
      data cbtn /10*' '/
      integer nbtn, ntrial
      integer outs(1000), nuouts, uouts(1000)
      integer i, j, k
      integer out(10000), ninp(10000), pntr, maxp, curinp, crninp
      integer curout
      data out, ninp /10000*0, 10000*0/
      logical inbtn
      integer result

      read(*, '(A)') input

      j = 1
      k = 1
      inbtn = .true.
      do 10 i = 1, 80
         if (input(i:i) .ne. ' ') then
            if (.not. inbtn) then
               k = 1
               j = j + 1
               inbtn = .true.
            end if
            cbtn(j)(k:k) = input(i:i)
            k = k + 1
         else
            inbtn = .false.
         end if
   10 continue
      nbtn = j

      nuouts = 0
      ntrial = nbtn ** 3
      do 30 i = 0, ntrial - 1
         k = i
         j = mod(k, nbtn)
         obtn(1) = cbtn(j+1)
         k = k / nbtn
         j = mod(k, nbtn)
         obtn(2) = cbtn(j+1)
         k = k / nbtn
         j = mod(k, nbtn)
         obtn(3) = cbtn(j+1)
         outs(i+1) = process(process(process(0, obtn(1)), obtn(2)),
     *    obtn(3))
         do 25 j = 1, nuouts
            if (outs(i+1) .eq. uouts(j)) go to 30
   25    continue
         nuouts = nuouts + 1
         uouts(nuouts) = outs(i+1)
   30 continue

      result = 0
      do 35 i = 1, nuouts
         result = result + uouts(i)
   35 continue
      print '(I0)', result



      pntr = 1
      maxp = 1

   40 continue
      curinp = out(pntr)
      crninp = ninp(pntr) + 1
      do 60 i = 1, nbtn
         curout = process(curinp, cbtn(i))
         do 50 j = 1, maxp
            if (curout .ne. out(j)) go to 50
            ninp(j) = min(ninp(j), crninp)
            go to 55
   50    continue
         maxp = maxp + 1
         out(maxp) = curout
         ninp(maxp) = crninp
   55    continue
   60 continue
      pntr = pntr + 1
      if (pntr .le. maxp) go to 40

      result = 0
      do 70 i = 1, maxp
            result = result + out(i)
   70 continue


      print '(I0)', result

      end


      integer function process(num, btn)
      implicit none
      integer num
      character(6) btn
      character(6) numstr
      character(1) ri, rj
      integer i, acc

      write(numstr, '(I0)') num


      if (btn(1:1) == ' ') then
         continue
      else if (btn == '[bksp]') then
         if (numstr(2:2) .eq. ' ') then
            numstr = '0'
         else if (len_trim(numstr) > 0) then
            numstr = numstr(1:len_trim(numstr)-1)
         end if
      else if (btn == '[oct] ') then
         write(numstr, '(O6)') num
      else if(btn(3:4) .eq. '->' ) then
         ri = btn(2:2)
         rj = btn(5:5)
         do i = 1, len_trim(numstr)
            if (numstr(i:i) .eq. ri) then
               numstr(i:i) = rj
            end if
         end do
      else if (btn(2:2) .eq. '/') then
         read(btn(3:3), '(I1)') acc
         write(numstr, '(I0)') num / acc
      else if (btn(2:2) .eq. '*') then
         read(btn(3:3), '(I1)') acc
         write(numstr, '(I0)') num * acc
      else
         ri = btn(2:2)
         acc = len_trim(numstr)
         numstr(acc+1:acc+1) = ri
      end if
      read (numstr, '(I100)') process
      write(numstr, '(I0)') process
      if (len_trim(numstr) .ge. 5) process = num
      return
      end