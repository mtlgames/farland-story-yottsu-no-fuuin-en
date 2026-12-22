; English text engine (docs/re/engine.md). Assembled by tools/engine.py onto a copy of the game's EXE that has been
; made longer, so that it also loads the free RAM behind the game's variables.
;
; Values from tools/engine.py (-equ / -strequ): EXE_FILE, FONT_FILE, ENGINE, ENGINE_END, TOK_LO, TOK_HI
;
; Bytes this engine adds to the game's text:
;   1B        nothing: fills a token up to the number of 8-pixel cells its text covers
;   1C        blank of an English text (narrow)
;   1D hh ll  token: draws a string of the pool, then goes on 3 cells right of where it began. For copies into a column
;             of fixed width: the blanks that pad the copy bring the cursor to the next column.
;   1E hh ll  token: draws a string of the pool and goes on behind it. For text put together piece by piece.
;   1F nn     cursor to pixel nn - 1 of the line
; A pool string stands at 800E0000 + 4 * (hh & 7F) * 80 + 4 * (ll & 7F).

.psx
.open EXE_FILE, 0x8000F800

FILL      equ 0x1B
NSP       equ 0x1C
TOK_CELL  equ 0x1D
TOK_TEXT  equ 0x1E
XPOS      equ 0x1F
CELL      equ 8
ROW_CELLS equ 30            ; the item windows count a line as 30 cells
GLYPH     equ 14            ; bytes per character of a font: advance, 13 rows
NGLYPH    equ 94

; text object (docs/re/text.md)
O_TEX  equ 0x04
O_STR  equ 0x08
O_W    equ 0x16
O_H    equ 0x18
O_X    equ 0x1A
O_Y    equ 0x1C
O_X0   equ 0x1E
O_Y0   equ 0x20
O_FONT equ 0x29
O_LINE equ 0x2A
O_PAL  equ 0x2B
O_WAIT equ 0x30

; ---------------------------------------------------------------------------------------------------------------------
; Hooks

.org 0x80028958             ; printer: the next character
    j       print_char
    lw      a1, O_STR(s0)

.org 0x800401C4             ; copy(to, from, n)
    j       copy_cells
    nop

.org 0x8005AD38             ; append(to, from)
    j       append
    nop

.org 0x8005AD70             ; append behind the string at to
    j       append_end
    nop

.org 0x8005AE54             ; strlen
    j       length
    nop

.org 0x80039958             ; text of the shop's lower window (buffer, item)
    j       shop_info
    nop

.org 0x800494E8             ; text of the weapon menu's lower window (unit, buffer, item)
    j       weapon_info
    nop

.org 0x8004C314             ; settings: the first row's label takes 14 cells, not the 89 bytes to the end of the buffer
    ori     a2, zero, 14

.org 0x8004E66C             ; dialogue box: five lines of 13 pixels
    jal     dialogue_box

.org 0x8004E6CC             ; the dialogue line goes into a larger buffer (256 bytes before)
    lui     a0, hi(event_line)
    move    s1, zero
    jal     0x8005AD38
    addiu   a0, a0, lo(event_line)
    ori     a2, zero, 2     ; frames per letter; Japanese has 4
    move    a3, zero
    lui     a0, 0x800D
    lw      a0, 0x5BFC(a0)
    ori     v0, zero, 1
    sw      v0, 0x10(sp)
    lui     a1, hi(event_line)
    addiu   a1, a1, lo(event_line)
    jal     0x800297C0
    addiu   a0, a0, 8

.org 0x8004A9DC             ; trade refused: clear the box first (a full Japanese prompt turned the page by itself)
    sw      sp, 0x10(sp)
.org 0x800326D8             ; item list: a blank went over the first byte of the head line, now a token
    nop

; the messages about a used item: name and message follow each other, and the window's size comes from their lengths
.org 0x80033220 :: jal copy_text
.org 0x80033238 :: jal copy_text
.org 0x8003326C :: jal copy_text
.org 0x800332C8 :: jal copy_text
.org 0x800332E4 :: jal copy_text
.org 0x80033370 :: jal copy_text
.org 0x800333F4 :: jal copy_text
.org 0x80033478 :: jal copy_text
.org 0x800334FC :: jal copy_text
.org 0x80033580 :: jal copy_text
.org 0x80033604 :: jal copy_text
.org 0x80033674 :: jal copy_text
.org 0x800336C8 :: jal copy_text
.org 0x800336E4 :: jal copy_text
.org 0x800338CC :: jal copy_text
.org 0x800338E8 :: jal copy_text
.org 0x80033EA4 :: jal copy_text
.org 0x80033EF8 :: jal copy_text

; the shop's quantity list: its rows were 10 cells each and wrapped by themselves, now each ends its line
.org 0x80039D00
    addiu   s0, s0, 6
.org 0x80039D08 :: jal price_row
.org 0x80039D1C
    sb      zero, -1(s0)

; "<name> is now a <class>": four columns of a 32-byte buffer (800B3D74) before, now one sentence
.org 0x80049250 :: jal sentence_start
.org 0x80049264 :: jal sentence_more
.org 0x80049284 :: jal sentence_more
.org 0x80049298 :: jal sentence_more
.org 0x8004BAFC             ; its window: 16,120,242,32 in place of ..,16: long names need the second line
    lui     v1, 0x0078
    ori     v1, v1, 0x0010
    sw      v1, 0x48(sp)
    lui     v0, 0x0020
    ori     v0, v0, 0x00F2
    sw      v0, 0x4C(sp)
    li      v0, 2
    nop

; ---------------------------------------------------------------------------------------------------------------------
.org ENGINE

; The printer comes here for each character. s0 = object, a1 = its string pointer (just being loaded).
; Goes on at: 80028968 the game's own code; 80028AAC wait; 80028A00 page full; 80028A9C letter drawn;
; 80029508 next character at once.
print_char:
    nop
    lbu     v1, 0(a1)
    li      t0, 0x2F
    beq     v1, t0, @@slash
    li      t0, 0x5C
    beq     v1, t0, @@game
    sltiu   t1, v1, 0x7F
    beqz    t1, @@game
    sltiu   t1, v1, 0x21
    beqz    t1, @@letter
    li      t0, 0x20
    beq     v1, t0, @@blank
    li      t0, FILL
    beq     v1, t0, @@skip1
    li      t0, NSP
    beq     v1, t0, @@narrow
    li      t0, XPOS
    beq     v1, t0, @@xpos
    li      t0, TOK_CELL
    beq     v1, t0, @@token
    li      t0, TOK_TEXT
    beq     v1, t0, @@token
    nop
@@game:
    j       0x80028968
    nop

@@slash:                        ; "//" is a slash, anything else a code of the game's
    lbu     t1, 1(a1)
    li      t0, 0x2F            ; the branch here has changed it
    bne     t1, t0, @@game
    nop
    b       @@letter
    nop

@@blank:                        ; a blank the game wrote: back onto the grid of 8 pixels, then the game goes on
    lhu     t0, O_X(s0)
    lhu     t1, O_X0(s0)
    lbu     t2, O_FONT(s0)
    subu    t0, t0, t1
    addiu   t0, t0, CELL - 1
    li      t3, 1
    beq     t2, t3, @@game      ; font 1 has cells of 7
    srl     t0, t0, 3
    sll     t0, t0, 3
    addu    t0, t0, t1
    j       0x80028968
    sh      t0, O_X(s0)

@@narrow:
    jal     space_width
    nop
    lhu     t0, O_X(s0)
    nop
    addu    t0, t0, v0
    sh      t0, O_X(s0)
@@skip1:
    addiu   a1, a1, 1
    j       0x80029508
    sw      a1, O_STR(s0)

@@xpos:
    lbu     t0, 1(a1)
    lhu     t1, O_X0(s0)
    addiu   a1, a1, 2
    addu    t0, t0, t1
    addiu   t0, t0, -1
    sh      t0, O_X(s0)
    j       0x80029508
    sw      a1, O_STR(s0)

@@wait:
    j       0x80028AAC
    nop
@@full:
    j       0x80028A00
    nop

@@letter:
    lbu     t2, O_WAIT(s0)
    nop
    bnez    t2, @@wait
    nop
    jal     glyph_of            ; t8 = glyph, t7 = its advance
    move    a0, v1
    jal     wrap                ; a line that is too long goes on in the next one
    move    a0, t7
    lh      t0, O_Y(s0)
    lh      t1, O_H(s0)
    nop
    slt     t1, t1, t0
    bnez    t1, @@full
    nop
    jal     draw
    nop
    lw      a1, O_STR(s0)
    li      t0, 0x2F
    lbu     t1, 0(a1)
    addiu   a1, a1, 1
    bne     t1, t0, @@drawn
    nop
    addiu   a1, a1, 1           ; "//"
@@drawn:
    j       0x80028A9C
    sw      a1, O_STR(s0)

@@token:
    lbu     t2, O_WAIT(s0)
    addiu   sp, sp, -0x20
    beqz    t2, @@token_now
    sw      v1, 0x10(sp)
    j       0x80028AAC
    addiu   sp, sp, 0x20
@@token_now:
    lbu     t0, 1(a1)
    lbu     t1, 2(a1)
    andi    t0, t0, 0x7F
    sll     t0, t0, 7
    andi    t1, t1, 0x7F
    addu    t0, t0, t1
    sll     t0, t0, 2
    lui     t1, 0x800E
    addu    t0, t0, t1
    sw      t0, 0x14(sp)        ; the string
    addiu   a1, a1, 3
    sw      a1, O_STR(s0)
    li      t1, TOK_CELL
    beq     v1, t1, @@cell
    move    a0, t0
    ; as a word of the text: on the next line if its first line doesn't fit here
    jal     measure
    lbu     a1, O_FONT(s0)
    lhu     t0, O_X(s0)
    lhu     t1, O_X0(s0)
    lw      a0, 0x14(sp)
    beq     t0, t1, @@text
    nop
    jal     wrap
    move    a0, v1
    lhu     t0, O_X(s0)
    lhu     t1, O_X0(s0)
    lw      a0, 0x14(sp)
    bne     t0, t1, @@text
    nop
    lbu     t0, 0(a0)           ; wrapped: without the blank in front
    li      t1, NSP
    bne     t0, t1, @@text
    nop
    addiu   a0, a0, 1
@@text:
    jal     draw_string
    nop
    j       0x80028A9C
    addiu   sp, sp, 0x20
@@cell:
    lhu     t0, O_X(s0)
    lhu     t1, O_Y(s0)
    sh      t0, 0x18(sp)
    jal     draw_string
    sh      t1, 0x1A(sp)
    lhu     t0, 0x18(sp)
    lhu     t1, 0x1A(sp)
    addiu   sp, sp, 0x20
    addiu   t0, t0, 3 * CELL
    sh      t0, O_X(s0)
    j       0x80028A9C
    sh      t1, O_Y(s0)

; Next line if a0 pixels (the last one is a gap) don't fit into this one. Uses t0, t1, t2.
wrap:
    lh      t0, O_X(s0)
    lh      t1, O_W(s0)
    addu    t0, t0, a0
    addiu   t0, t0, -1
    slt     t0, t1, t0
    beqz    t0, @@fits
    lhu     t0, O_X0(s0)
    lbu     t1, O_LINE(s0)
    lhu     t2, O_Y(s0)
    sh      t0, O_X(s0)
    addu    t2, t2, t1
    sh      t2, O_Y(s0)
@@fits:
    jr      ra
    nop

; v0 = pixels of an English blank in the object's font. Uses t0.
space_width:
    lbu     t0, O_FONT(s0)
    nop
    xori    t0, t0, 2
    beqz    t0, @@small
    li      v0, SPACE_SMALL
    li      v0, SPACE_BIG
@@small:
    jr      ra
    nop

; a0 = character 21-7E: t8 = its glyph in the object's font, t7 = the advance. Uses t0, t1.
glyph_of:
    lbu     t0, O_FONT(s0)
glyph_in:                       ; the same with t0 = font
    addiu   t1, a0, -0x21
    sll     t7, t1, 4
    sll     t1, t1, 1
    subu    t1, t7, t1          ; * 14
    la      t8, font_big
    xori    t0, t0, 2
    bnez    t0, @@big
    nop
    addiu   t8, t8, GLYPH * NGLYPH
@@big:
    addu    t8, t8, t1
    lbu     t7, 0(t8)
    jr      ra
    nop

; Draw the glyph t8 at the object's cursor and move on by t7. Keeps a*, s*; uses v0, v1, t0-t9.
draw:
    addiu   sp, sp, -0x10
    sw      ra, 0(sp)
    sw      a0, 4(sp)
    sw      a1, 8(sp)
    sw      a2, 0xC(sp)
    lbu     t0, O_FONT(s0)
    lhu     a1, O_Y(s0)
    li      t1, 2
    beq     t0, t1, @@top       ; font 2: 13 pixels up, the others 14
    addiu   a1, a1, -13
    addiu   a1, a1, -1
@@top:
    lhu     a0, O_X(s0)
    addiu   a1, a1, 1
    li      a2, 4               ; the shadow, one pixel right and down
    jal     plot
    addiu   a0, a0, 1
    lbu     a2, O_PAL(s0)
    addiu   a0, a0, -1
    addiu   a1, a1, -1
    jal     plot
    addiu   a2, a2, 1
    lhu     t0, O_X(s0)
    lw      ra, 0(sp)
    addu    t0, t0, t7
    sh      t0, O_X(s0)
    lw      a0, 4(sp)
    lw      a1, 8(sp)
    lw      a2, 0xC(sp)
    jr      ra
    addiu   sp, sp, 0x10

; The pixels of glyph t8 in colour a2 with its corner at a0, a1; whatever lies outside the box is left out.
; Uses v0, v1, t0-t6, t9.
plot:
    lh      t0, O_W(s0)
    lw      t1, O_TEX(s0)
    addiu   t2, t0, 3
    srl     t2, t2, 2
    sll     t2, t2, 1           ; bytes per row
    sll     t3, a1, 16
    sra     t3, t3, 16          ; row
    mult    t3, t2
    li      t4, 1               ; row of the glyph + 1
    mflo    t5
    addu    t1, t1, t5          ; start of the row in the texture
@@row:
    lh      t6, O_H(s0)
    bltz    t3, @@next_row
    slt     t6, t3, t6
    beqz    t6, @@done
    addu    t5, t8, t4
    lbu     t5, 0(t5)           ; eight pixels
    move    t6, a0
@@pixel:
    beqz    t5, @@next_row
    andi    v0, t5, 0x80
    beqz    v0, @@next_pixel
    slt     v0, t6, t0
    beqz    v0, @@next_row
    srl     v0, t6, 1
    addu    v0, v0, t1
    lbu     v1, 0(v0)
    andi    t9, t6, 1
    beqz    t9, @@left
    nop
    andi    v1, v1, 0x0F
    sll     t9, a2, 4
    or      v1, v1, t9
    b       @@next_pixel
    sb      v1, 0(v0)
@@left:
    andi    v1, v1, 0xF0
    or      v1, v1, a2
    sb      v1, 0(v0)
@@next_pixel:
    sll     t5, t5, 1
    andi    t5, t5, 0xFF
    b       @@pixel
    addiu   t6, t6, 1
@@next_row:
    addu    t1, t1, t2
    addiu   t3, t3, 1
    addiu   t4, t4, 1
    slti    t6, t4, GLYPH
    bnez    t6, @@row
    nop
@@done:
    jr      ra
    nop

; Draw the string a0 into the object s0 at its cursor, all at once. Knows letters, two-byte characters, line breaks,
; the engine's bytes 1C and 1F, and the codes // /fN/ /pN/ /lX,Y/ (tools/engine.py refuses others in the token pool).
draw_string:
    addiu   sp, sp, -0x20
    sw      ra, 0x10(sp)
    sw      s1, 0x14(sp)
    move    s1, a0
@@next:
    lbu     v1, 0(s1)
    addiu   s1, s1, 1
    beqz    v1, @@end
    sltiu   t0, v1, 0x21
    bnez    t0, @@code
    sltiu   t0, v1, 0x7F
    beqz    t0, @@wide
    li      t0, 0x2F
    bne     v1, t0, @@glyph
    nop
    lbu     v1, 0(s1)
    addiu   s1, s1, 1
    bne     v1, t0, @@slash
    nop
@@glyph:
    jal     glyph_of
    move    a0, v1
    jal     draw
    nop
    b       @@next
    nop

@@code:
    li      t0, 0x0A
    beq     v1, t0, @@line
    li      t0, NSP
    beq     v1, t0, @@narrow
    li      t0, XPOS
    beq     v1, t0, @@xpos
    li      t0, 0x20
    bne     v1, t0, @@next
    li      v0, CELL
    b       @@advance
    nop
@@narrow:
    jal     space_width
    nop
@@advance:
    lhu     t0, O_X(s0)
    nop
    addu    t0, t0, v0
    b       @@next
    sh      t0, O_X(s0)
@@line:
    lhu     t0, O_X0(s0)
    lhu     t1, O_Y(s0)
    lbu     t2, O_LINE(s0)
    sh      t0, O_X(s0)
    addu    t1, t1, t2
    b       @@next
    sh      t1, O_Y(s0)
@@xpos:
    lbu     t0, 0(s1)
    lhu     t1, O_X0(s0)
    addiu   s1, s1, 1
    addu    t0, t0, t1
    addiu   t0, t0, -1
    b       @@next
    sh      t0, O_X(s0)

@@wide:                         ; the game's own glyph
    lw      t0, O_STR(s0)
    addiu   t1, s1, -1
    sw      t0, 0x18(sp)
    sw      t1, O_STR(s0)
    jal     0x8002828C
    move    a0, s0
    lw      t0, 0x18(sp)
    lbu     t1, O_FONT(s0)
    sw      t0, O_STR(s0)
    xori    t1, t1, 2
    addiu   s1, s1, 1
    beqz    t1, @@advance
    li      v0, 12
    b       @@advance
    li      v0, 16

@@slash:
    li      t0, 0x66            ; f
    beq     v1, t0, @@font
    li      t0, 0x70            ; p
    beq     v1, t0, @@palette
    li      t0, 0x6C            ; l
    bne     v1, t0, @@next
    nop
    jal     number
    nop
    lhu     t0, O_X0(s0)
    sll     v0, v0, 3
    addu    v0, v0, t0
    jal     number
    sh      v0, O_X(s0)
    lbu     t0, O_LINE(s0)
    lhu     t1, O_Y0(s0)
    mult    v0, t0
    mflo    v0
    addu    v0, v0, t1
    b       @@next
    sh      v0, O_Y(s0)
@@font:
    jal     number
    nop
    b       @@next
    sb      v0, O_FONT(s0)
@@palette:
    jal     number
    nop
    b       @@next
    sb      v0, O_PAL(s0)

@@end:
    lw      ra, 0x10(sp)
    lw      s1, 0x14(sp)
    jr      ra
    addiu   sp, sp, 0x20

; v0 = the decimal number at s1; s1 goes behind it and the character after it. Uses v1, t0, t1.
number:
    move    v0, zero
@@digit:
    lbu     v1, 0(s1)
    addiu   s1, s1, 1
    addiu   v1, v1, -0x30
    sltiu   t0, v1, 10
    beqz    t0, @@end
    sll     t1, v0, 3
    sll     v0, v0, 1
    addu    v0, v0, t1
    b       @@digit
    addu    v0, v0, v1
@@end:
    jr      ra
    nop

; a0 = string, a1 = font: v0 = the 8-pixel cells it covers (a line break fills the line up), v1 = pixels of its first
; line. Keeps the other a*, s* and t9 free of change; uses t0-t8.
measure:
    addiu   sp, sp, -0x10
    sw      ra, 0(sp)
    sw      a0, 4(sp)
    sw      a1, 8(sp)
    move    t2, a0
    move    t3, zero            ; pixels of this line
    move    t4, zero            ; cells of the lines before
    li      t5, -1              ; pixels of the first line
@@next:
    lbu     a0, 0(t2)
    addiu   t2, t2, 1
    beqz    a0, @@end
    sltiu   t0, a0, 0x21
    bnez    t0, @@code
    sltiu   t0, a0, 0x7F
    beqz    t0, @@wide
    li      t0, 0x2F
    bne     a0, t0, @@glyph
    nop
    lbu     t6, 0(t2)
    addiu   t2, t2, 1
    beq     t6, t0, @@glyph
    li      t0, 0x6C
    bne     t6, t0, @@not_place
    li      t0, 0x66
    bgez    t5, @@to_slash
    nop
    b       @@to_slash
    move    t5, zero            ; /lX,Y/ sets the column too
@@not_place:
    bne     t6, t0, @@to_slash
    nop
    lbu     a1, 0(t2)           ; font: one digit
    nop
    addiu   a1, a1, -0x30
@@to_slash:
    lbu     t6, 0(t2)
    addiu   t2, t2, 1
    beqz    t6, @@end
    xori    t6, t6, 0x2F
    bnez    t6, @@to_slash
    nop
    b       @@next
    nop
@@glyph:
    jal     glyph_in
    move    t0, a1
    b       @@next
    addu    t3, t3, t7
@@wide:
    addiu   t2, t2, 1
    xori    t0, a1, 2
    bnez    t0, @@next
    addiu   t3, t3, 16
    b       @@next
    addiu   t3, t3, -4
@@code:
    li      t0, 0x20
    beq     a0, t0, @@add
    li      t6, CELL
    li      t0, NSP
    beq     a0, t0, @@space
    li      t0, XPOS
    beq     a0, t0, @@xpos
    li      t0, 0x0A
    bne     a0, t0, @@next
    nop
    bgez    t5, @@later_line
    nop
    move    t5, t3
@@later_line:
    addiu   t4, t4, ROW_CELLS
    b       @@next
    move    t3, zero
@@space:
    xori    t0, a1, 2
    bnez    t0, @@add
    li      t6, SPACE_BIG
    li      t6, SPACE_SMALL
@@add:
    b       @@next
    addu    t3, t3, t6
@@xpos:
    lbu     t3, 0(t2)
    addiu   t2, t2, 1
    bgez    t5, @@next
    addiu   t3, t3, -1
    b       @@next
    move    t5, zero            ; a text that sets its own column never goes to the next line
@@end:
    bgez    t5, @@first_known
    nop
    move    t5, t3
@@first_known:
    addiu   t3, t3, CELL - 1
    srl     t3, t3, 3
    addu    v0, t4, t3
    move    v1, t5
    lw      ra, 0(sp)
    lw      a0, 4(sp)
    lw      a1, 8(sp)
    jr      ra
    addiu   sp, sp, 0x10

; at = 1 if the string a1 stands in the token pool
.macro in_pool, reg
    la      at, TOK_LO
    subu    at, reg, at
    sltiu   at, at, TOK_HI - TOK_LO
.endmacro

; Write the token a2 (1D or 1E) for the string a1 to a0; a0 goes behind it. Uses t0.
put_token:
    sb      a2, 0(a0)
    srl     t0, a1, 9
    ori     t0, t0, 0x80
    sb      t0, 1(a0)
    srl     t0, a1, 2
    ori     t0, t0, 0x80
    sb      t0, 2(a0)
    jr      ra
    addiu   a0, a0, 3

; copy(to, from, n) into a column: a pool string becomes a token and n - 3 blanks. Returns n for it.
copy_cells:
    in_pool a1
    bnez    at, @@pool
    nop
    addiu   sp, sp, -8          ; the two instructions under the hook
    j       0x800401CC
    move    a3, zero
@@pool:
    addiu   sp, sp, -8
    sw      ra, 0(sp)
    sw      a2, 4(sp)
    jal     put_token
    li      a2, TOK_CELL
    lw      a2, 4(sp)
    li      t0, 0x20
    addiu   t1, a2, -3
@@blank:
    blez    t1, @@done
    addiu   t1, t1, -1
    sb      t0, 0(a0)
    b       @@blank
    addiu   a0, a0, 1
@@done:
    lw      ra, 0(sp)
    move    v0, a2
    jr      ra
    addiu   sp, sp, 8

; copy(to, from, n) for text that goes on right behind it: a token, filled up to the cells its text covers, then
; blanks. Returns those cells, which is what the game takes for the length.
copy_text:
    in_pool a1
    bnez    at, @@pool
    nop
    j       copy_cells
    nop
@@pool:
    addiu   sp, sp, -0x18
    sw      ra, 0x10(sp)
    sw      a2, 0x14(sp)
    jal     put_text
    nop
    lw      a2, 0x14(sp)
    li      t0, 0x20
    subu    t1, a2, v0
@@blank:
    blez    t1, @@done
    addiu   t1, t1, -1
    sb      t0, 0(a0)
    b       @@blank
    addiu   a0, a0, 1
@@done:
    lw      ra, 0x10(sp)
    nop
    jr      ra
    addiu   sp, sp, 0x18

; Token 1E for the string a1 at a0, filled up with 1B; a0 goes behind it, v0 = bytes written.
put_text:
    addiu   sp, sp, -0x10
    sw      ra, 0(sp)
    sw      a0, 4(sp)
    sw      a1, 8(sp)
    lbu     t0, 0(a1)
    li      t1, XPOS
    beq     t0, t1, @@put       ; a text with a column of its own (unit list): no filling, its buffer is tight
    li      v0, 3
    move    a0, a1
    jal     measure
    move    a1, zero
    lw      a0, 4(sp)
@@put:
    lw      a1, 8(sp)
    jal     put_token
    li      a2, TOK_TEXT
    li      t0, FILL
    li      t1, 3
@@fill:
    slt     t2, t1, v0
    beqz    t2, @@done
    addiu   t1, t1, 1
    sb      t0, 0(a0)
    b       @@fill
    addiu   a0, a0, 1
@@done:
    lw      ra, 0(sp)
    addiu   v0, t1, -1
    jr      ra
    addiu   sp, sp, 0x10

; append(to, from): v0 = the new end
append:
    in_pool a1
    bnez    at, @@pool
    nop
    lbu     v0, 0(a1)           ; as in the game
    nop
    beqz    v0, @@end
    addiu   a1, a1, 1
@@copy:
    sb      v0, 0(a0)
    lbu     v0, 0(a1)
    addiu   a0, a0, 1
    bnez    v0, @@copy
    addiu   a1, a1, 1
@@end:
    sb      zero, 0(a0)
    jr      ra
    move    v0, a0
@@pool:
    addiu   sp, sp, -8
    sw      ra, 0(sp)
    jal     put_text
    nop
    sb      zero, 0(a0)
    lw      ra, 0(sp)
    move    v0, a0
    jr      ra
    addiu   sp, sp, 8

append_end:
    lbu     v0, 0(a0)
    nop
    beqz    v0, append
    nop
    b       append_end
    addiu   a0, a0, 1

; number(to, value, digits = 5) with a line break behind it
price_row:
    li      v0, 0x0A
    j       0x80040220
    sb      v0, 5(a0)

; copies of the class change message: a1 behind what stands in the buffer, as a bare token (3 bytes)
sentence_start:
    lui     a0, 0x800B
    sb      zero, 0x3D74(a0)
sentence_more:
    la      a0, 0x800B3D74
    in_pool a1
    beqz    at, append_end
    nop
@@end:
    lbu     v0, 0(a0)
    nop
    bnez    v0, @@end
    addiu   a0, a0, 1
    addiu   a0, a0, -1
    li      a2, TOK_TEXT
    addiu   sp, sp, -8
    sw      ra, 0(sp)
    jal     put_token
    nop
    lw      ra, 0(sp)
    sb      zero, 0(a0)
    jr      ra
    addiu   sp, sp, 8

; strlen: a pool string is as long as the cells it covers
length:
    in_pool a0
    beqz    at, @@count
    move    v0, zero
    addiu   sp, sp, -8
    sw      ra, 0(sp)
    jal     measure
    move    a1, zero
    lw      ra, 0(sp)
    nop
    jr      ra
    addiu   sp, sp, 8
@@count:
    lbu     v1, 0(a0)
    addiu   a0, a0, 1
    beqz    v1, @@done
    nop
    b       @@count
    addiu   v0, v0, 1
@@done:
    jr      ra
    nop

; ---------------------------------------------------------------------------------------------------------------------
; Dialogue box: after the box is set up (a0 = object, a1 = flags, in place of 800277AC)
dialogue_box:
    li      t0, 13
    sh      a1, 0x26(a0)
    sb      t0, O_LINE(a0)
    sh      t0, O_Y0(a0)
    jr      ra
    sh      t0, O_Y(a0)

; Item tables: records of 14 (hex) bytes, name +0, mask of the classes that can use it +10; then arrays of pointers
ITEM_NAME    equ 0x800990F0
ITEM_MASK    equ 0x80099100
ITEM_DESC    equ 0x800998D4
ITEM_EFFECT  equ 0x80099A68
CLASS_MASK   equ 0x80099C0C
CLASS_NAME   equ 0x80099C64
USERS_LABEL  equ 0x80099CB8
USERS_NONE   equ 0x80099CBC
USERS_ALL    equ 0x80099CC0
PERSON       equ 0x80098664

; v0 = reg * 20
.macro item_offset, reg
    sll     at, reg, 2
    addu    at, at, reg
    sll     v0, at, 2
.endmacro

; Append who can use item a1 to a0: "Users: A, B, C", or the lines for all and none. v0 = the new end.
users:
    addiu   sp, sp, -0x20
    sw      ra, 0x10(sp)
    sw      s0, 0x14(sp)
    sw      s1, 0x18(sp)
    item_offset a1
    lui     t0, hi(ITEM_MASK)
    addu    t0, t0, v0
    lw      s0, lo(ITEM_MASK)(t0)
    la      t1, USERS_NONE
    beqz    s0, @@one
    nop
    li      t0, 0x03FFFFFF
    la      t1, USERS_ALL
    beq     s0, t0, @@one
    nop
    lw      a1, USERS_LABEL
    jal     append
    move    s1, zero
    move    a0, v0
    move    t9, zero            ; 1 behind the first name (append leaves t9 alone)
@@class:
    lui     t0, hi(CLASS_MASK)
    addu    t0, t0, s1
    lw      t0, lo(CLASS_MASK)(t0)
    move    v0, a0
    beqz    t0, @@end
    and     t0, t0, s0
    beqz    t0, @@next
    lui     t0, hi(CLASS_NAME)
    addu    t0, t0, s1
    beqz    t9, @@name
    lw      a1, lo(CLASS_NAME)(t0)
    li      t0, 0x2C
    sb      t0, 0(a0)
    li      t0, NSP
    sb      t0, 1(a0)
    addiu   a0, a0, 2
@@name:
    jal     append
    li      t9, 1
    move    a0, v0
@@next:
    b       @@class
    addiu   s1, s1, 4
@@one:
    lw      a1, 0(t1)
    jal     append
    nop
@@end:
    lw      ra, 0x10(sp)
    lw      s0, 0x14(sp)
    lw      s1, 0x18(sp)
    jr      ra
    addiu   sp, sp, 0x20

; shop_info(buffer, item): name, description (two lines), users, effect
shop_info:
    addiu   sp, sp, -0x18
    sw      ra, 0x10(sp)
    sw      a1, 0x14(sp)
    item_offset a1
    lui     t0, hi(ITEM_NAME)
    addu    t0, t0, v0
    lw      a1, lo(ITEM_NAME)(t0)
    jal     append
    nop
    move    a0, v0
    la      a1, row_1
    lw      a2, 0x14(sp)
    jal     item_text
    li      a3, 3
    lw      ra, 0x10(sp)
    nop
    jr      ra
    addiu   sp, sp, 0x18

; weapon_info(unit, buffer, item): "<name>, choose...", then the same from row 2
weapon_info:
    addiu   sp, sp, -0x18
    sw      ra, 0x10(sp)
    sw      a2, 0x14(sp)
    lbu     t0, 0xC(a0)
    move    a0, a1
    sll     t0, t0, 2
    lui     t1, hi(PERSON)
    addu    t1, t1, t0
    lw      a1, lo(PERSON)(t1)
    jal     append
    nop
    lw      a1, choose_ptr
    jal     append
    move    a0, v0
    move    a0, v0
    la      a1, row_2
    lw      a2, 0x14(sp)
    jal     item_text
    li      a3, 4
    lw      ra, 0x10(sp)
    nop
    jr      ra
    addiu   sp, sp, 0x18

; Behind a0: the code a1, the description of item a2, and from row a3 on its users and its effect
item_text:
    addiu   sp, sp, -0x18
    sw      ra, 0x10(sp)
    sw      a2, 0x14(sp)
    sw      a3, 0xC(sp)         ; append leaves its caller's frame alone
    jal     append
    nop
    move    a0, v0
    lw      t0, 0x14(sp)
    lui     t1, hi(ITEM_DESC)
    sll     t0, t0, 2
    addu    t1, t1, t0
    lw      a1, lo(ITEM_DESC)(t1)
    jal     append
    nop
    move    a0, v0
    la      a1, row_3
    lw      t0, 0xC(sp)
    li      t1, 3
    beq     t0, t1, @@row
    nop
    la      a1, row_4
@@row:
    jal     append
    nop
    move    a0, v0
    jal     users
    lw      a1, 0x14(sp)
    li      t0, 0x0A
    sb      t0, 0(v0)
    lw      t0, 0x14(sp)
    lui     t1, hi(ITEM_EFFECT)
    sll     t0, t0, 2
    addu    t1, t1, t0
    lw      a1, lo(ITEM_EFFECT)(t1)
    jal     append
    addiu   a0, v0, 1
    lw      ra, 0x10(sp)
    nop
    jr      ra
    addiu   sp, sp, 0x18

.align 4
choose_ptr:                     ; "'s weapons: ..." of the weapon menu; tools/engine.py keeps it up to date
    .word   0x80098018
row_1:  .asciiz "/l0,1/"
row_2:  .asciiz "/l0,2/"
row_3:  .asciiz "/l0,3/"
row_4:  .asciiz "/l0,4/"

.align 4
font_big:                       ; BIG, then SMALL (tools/font.py)
    .incbin FONT_FILE

.align 4
event_line:
    .fill   EVENT_BYTES

.if org() > ENGINE_END
    .error "the engine doesn't fit in front of the string pool"
.endif

.close
