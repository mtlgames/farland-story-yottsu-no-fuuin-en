; English text engine (docs/re/engine.md). Assembled by tools/engine.py onto a copy of the game's EXE that has been
; made longer, so that it also loads the free RAM behind the game's variables.
;
; Values from tools/engine.py (-equ / -strequ): EXE_FILE, FONT_FILE, ENGINE, ENGINE_END, TOK_LO, TOK_HI, and MOVIES, CARD_*
; from tools/subtitles.py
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

; movie player
MOVIE       equ 0x800B5120      ; pointer to its block of memory
MOVIE_BLOCK equ 0x65A70         ; the block's size in the original; behind it stand:
W_INK       equ 0               ;   letters, 1 bit a pixel, SUB_ROWS rows of 256
W_EDGE      equ 0x400           ;   letters and outline
W_BALL      equ 0x800           ;   the title's place without the title (24 bits a pixel), taken from the movie itself
W_CARD      equ (W_BALL + CARD_W * CARD_H * 3)  ; the title: 64 colours, then a byte a pixel: 0 keep, 1 ball, else colour
CARD_SIZE   equ (192 + CARD_W * CARD_H)
MOVIE_WORK  equ ((W_CARD + CARD_SIZE + 3) / 4 * 4)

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
.org 0x8004C3D0             ; settings with the battle animation off: a third row. The Japanese second row fills its line and
    jal     copy_next_row   ; wraps by itself

.org 0x8004E66C            ; dialogue box: five lines of 13 pixels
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

; the list of partners to trade with: the same with its rows of 10 cells
.org 0x8004A27C :: jal partner_row
.org 0x8004A2C0
    sb      zero, 0xD7(v0)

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

; dialogue: lines the game only speaks, and time to read
.org 0x8004EC14             ; a chunk of the event file has been loaded: wait for the script's next op 25, or go on?
    j       chain_state
    nop
.org 0x8004EB04 :: jal dialogue_tick
.org 0x8002EA14 :: jal line_busy
.org 0x8002E570             ; op 25: v0 = its state, 0 new, 1 running, and 2 held back by next_stop
    j       stop_state
    addiu   t0, v0, -1
.org 0x8002E59C :: jal next_stop

; movies: subtitles and the title card
.org 0x80065848             ; start a movie (its place on the disc, ...)
    j       movie_start
    nop
.org 0x800653B0             ; the player's block of memory gets MOVIE_WORK bytes more
    ori     a1, a1, (MOVIE_BLOCK + MOVIE_WORK) & 0xFFFF     ; the lui before it holds 6
.org 0x80065618             ; the next frame has come from the disc
    jal     movie_number
    lw      v1, 0x18(s1)
    nop
    nop
.org 0x80065C00 :: jal movie_frame  ; a frame goes to the decoder
.org 0x800655C0 :: jal movie_column ; 16 columns of it go to the screen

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
    beq     t1, t0, @@letter
    li      t0, 0x63
    bne     t1, t0, @@game
    nop
    jal     page_read           ; "/c": the next page comes when there was time to read this one
    nop
    bnez    v0, @@game
    lw      a1, O_STR(s0)
    j       0x80028AAC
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
    jal     count_letter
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

; copy(to, from, n) on a new line, one cell in like the rows above. Returns two more than copy_cells does.
copy_next_row:
    addiu   sp, sp, -8
    sw      ra, 4(sp)
    li      t0, 0x0A
    sb      t0, 0(a0)
    li      t0, 0x20
    sb      t0, 1(a0)
    jal     copy_cells
    addiu   a0, a0, 2
    lw      ra, 4(sp)
    addiu   v0, v0, 2
    jr      ra
    addiu   sp, sp, 8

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

; one name of the list of partners to trade with: 9 bytes and the end of the line
partner_row:
    addiu   sp, sp, -0x18
    sw      ra, 0x10(sp)
    sw      a0, 0x14(sp)
    jal     0x800401C4
    li      a2, 9
    lw      a0, 0x14(sp)
    lw      ra, 0x10(sp)
    li      v0, 0x0A
    sb      v0, 9(a0)
    jr      ra
    addiu   sp, sp, 0x18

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

; ---------------------------------------------------------------------------------------------------------------------
; Dialogue: lines the game only speaks, and time to read
;
; An event file is a row of chunks: portrait, text, voice. The game stops after each and waits for the script's op 25,
; except behind a portrait. tools/spoken.py adds portrait and text in front of voices that had none, and marks what was
; a stop of its own before with CHAIN in the chunk's second half-word: such a chunk follows the one before at once, so
; the scripts need no change.

CONTEXT equ 0x800D5BFC      ; pointer to the event player's variables: +0 type and +2 kind of the last chunk loaded,
                            ; +8 the text object, +48 chunks in all, +4C chunks done, +58 type of the chunk before
CHAIN   equ 0x4000

; s0 = the player's state byte, a0 = 0, a1 = 1. States: 5 waits for op 25, 4 plays the chunk, 6 skips it (op 2A).
chain_state:
    lw      v1, CONTEXT
    nop
    lhu     t0, 2(v1)
    lh      v0, 0x58(v1)
    andi    t1, t0, CHAIN
    beqz    t1, @@own
    andi    t0, t0, CHAIN - 1
    b       @@chained
    sh      t0, 2(v1)
@@own:
    bne     v0, a1, @@done      ; behind a portrait: chained as well
    li      v0, 5
@@chained:
    lbu     v0, 0x15A(v1)       ; 0: the chunk before was skipped
    nop
    bnez    v0, @@done
    li      v0, 4
    li      v0, 6
@@done:
    j       0x8004ECC4
    sb      v0, 0(s0)

; The printer's call for the dialogue window, once a frame.
dialogue_tick:
    lui     t0, hi(line_time)
    lhu     t1, lo(line_time)(t0)
    nop
    addiu   t1, t1, 1
    j       0x80028704
    sh      t1, lo(line_time)(t0)

; A letter is about to be drawn: count the letters of the page, and the time from the last one on. Keeps t7, t8.
count_letter:
    lbu     t0, O_FONT(s0)
    li      t1, 2
    bne     t0, t1, @@done
    lui     t2, hi(line_time)
    sh      zero, lo(line_time)(t2)
    lhu     t0, O_X(s0)
    lhu     t1, O_X0(s0)
    lhu     t3, lo(line_letters)(t2)
    bne     t0, t1, @@count
    lhu     t0, O_Y(s0)
    lhu     t1, O_Y0(s0)
    nop
    bne     t0, t1, @@count
    nop
    move    t3, zero            ; the first of a page
@@count:
    addiu   t3, t3, 1
    sh      t3, lo(line_letters)(t2)
@@done:
    jr      ra
    nop

; v0 = 0 while the page in the dialogue window needs more time: 1.5 frames a letter and 20 more. Uses t0-t2.
was_read:
    lui     t2, hi(line_time)
    lhu     t0, lo(line_letters)(t2)
    lhu     t1, lo(line_time)(t2)
    srl     v0, t0, 1
    addu    t0, t0, v0
    addiu   t0, t0, 20
    slt     v0, t1, t0
    jr      ra
    xori    v0, v0, 1

; The same for a page that ends inside a line (s0 = text object). Other windows, and a player who presses circle, don't wait.
page_read:
    lw      t0, CONTEXT
    li      v0, 1
    addiu   t0, t0, 8
    bne     t0, s0, @@done
    lui     t1, 0x800E
    lhu     t1, -0x7182(t1)     ; buttons just pressed
    nop
    andi    t1, t1, 0x20
    beqz    t1, was_read
    nop
@@done:
    jr      ra
    nop

; Op 2B asks each frame whether the voice is still speaking (circle ends the wait): v0 = 0 when the script can go on.
; With the voice over, a line stays until there was time to read it, unless more speech for it follows.
line_busy:
    addiu   sp, sp, -0x18
    sw      ra, 0x10(sp)
    jal     0x8004E740
    nop
    li      t1, 1
    lui     t4, hi(line_passed)
    sh      t1, lo(line_passed)(t4)     ; whether it ends by itself or with circle, next_stop needn't hold the line
    bnez    v0, @@done
    lw      t0, CONTEXT
    nop
    lhu     t1, 0x18(t0)
    lh      t2, 0x4C(t0)
    beqz    t1, @@done          ; no window yet
    lw      t3, 0x48(t0)
    lbu     t1, 0x36(t0)
    slt     t2, t2, t3
    beqz    t2, @@last
    lh      t3, 0(t0)
    nop
    bnez    t3, @@last
    nop
    b       @@done              ; a voice comes next: that one's end decides
    sh      zero, lo(line_passed)(t4)
@@last:
    andi    t1, t1, 0x20
    beqz    t1, @@done          ; still typing
    li      v0, 1
    jal     was_read
    nop
    xori    v0, v0, 1
@@done:
    lw      ra, 0x10(sp)
    nop
    jr      ra
    addiu   sp, sp, 0x18

; Op 25 starts the next stop of the event file. Some scripts do so without an op 2B for the line that stands there, and the new
; line would wipe it out. In place of 8004E780(what to start, state): hold on until the line is typed and there was time
; to read it. Not for a voice alone, which leaves the line, nor after an op 2B, which has seen to it or was ended with
; circle. HOLD_MAX: never wait for ever.
; While it holds, the op's state must not be 0: op 06 (do the next op n times) counts an op that returns with 0 as done, and
; the voice of a line, started by the second of two ops 25, would be lost.
HOLD_MAX equ 600
stop_state:
    bnez    t0, @@start
    li      v0, 5
    j       0x8002E5B8          ; running: until the player is ready again
    nop
@@start:
    j       0x8002E578
    nop
next_stop:
    addiu   sp, sp, -0x18
    sw      ra, 0x10(sp)
    lw      t0, CONTEXT
    lui     t4, hi(line_passed)
    lhu     t1, lo(line_passed)(t4)
    lhu     t2, 0x18(t0)
    bnez    t1, @@go
    lh      t3, 0(t0)
    beqz    t2, @@go            ; no window
    nop
    beqz    t3, @@go            ; a voice
    lhu     t1, lo(line_held)(t4)
    nop
    sltiu   t2, t1, HOLD_MAX
    beqz    t2, @@go
    addiu   t1, t1, 1
    sh      t1, lo(line_held)(t4)
    lbu     t1, 0x36(t0)
    nop
    andi    t1, t1, 0x20
    beqz    t1, @@hold          ; still typing
    lui     t1, 0x800E
    lhu     t1, -0x7182(t1)     ; buttons just pressed
    nop
    andi    t1, t1, 0x20
    bnez    t1, @@go
    nop
    jal     was_read
    nop
    bnez    v0, @@go
    nop
@@hold:
    li      t0, 2
    sh      t0, 8(s0)
    lw      ra, 0x10(sp)
    j       0x8002E5E0          ; the op comes again in the next frame
    addiu   sp, sp, 0x18
@@go:
    sh      zero, 8(s0)         ; the op counts it up to 1 now
    lui     t4, hi(line_passed)
    sh      zero, lo(line_passed)(t4)
    sh      zero, lo(line_held)(t4)
    lui     a0, 0x8009
    lhu     a0, 0x7A10(a0)
    la      a1, 0x80097A0E
    lw      ra, 0x10(sp)
    j       0x8004E780
    addiu   sp, sp, 0x18

.align 4
line_time:                      ; frames since the last letter
    .halfword 0
line_letters:                   ; letters on the page
    .halfword 0
line_passed:                    ; 1: an op 2B has waited for the line, or circle has ended it
    .halfword 0
line_held:                      ; frames next_stop has waited
    .halfword 0

; ---------------------------------------------------------------------------------------------------------------------
; Movies: subtitles, and the English title in the opening's title card
;
; The player decodes a frame in 16 strips, 16 pixels wide, 24 bits a pixel, and sends each to the screen with LoadImage.
; A subtitle is drawn into two bitmaps when it starts (letters; letters and outline), and movie_column puts them into the
; strips before they go. tools/subtitles.py makes the texts and the title's pixels and fills in movie_table.

SUB_ROWS    equ 32
SUB_Y       equ 196             ; the bitmaps' first row on the screen
SUB_PITCH   equ 13
STRIDE      equ 48              ; bytes per row of a strip

; movie_vars
V_NEXT  equ 0x00                ; next subtitle: {u8 frames since the last one's end, u8 frames it stays, text, 0}
V_LOAD  equ 0x04                ; number of the last frame read
V_NOW   equ 0x08                ; frame being shown
V_START equ 0x0C                ; the current subtitle's first frame, and the first one without it
V_END   equ 0x10
V_TEXT  equ 0x14                ; its text until it is drawn, then 0
V_ON    equ 0x18                ; it is on the screen
V_CARD  equ 0x1C                ; 1: this is the movie with the title card, 2: the title is unpacked

; a0 = the movie's place on the disc: minute, second, sector in BCD
movie_start:
    lw      t0, 0(a0)
    la      t1, movie_table
    sll     t0, t0, 8
    srl     t0, t0, 8
    move    t4, t1
@@next:
    lw      t2, 0(t1)
    lw      t3, 4(t1)
    beqz    t2, @@found         ; not in the table; its last row has no texts
    nop
    bne     t2, t0, @@next
    addiu   t1, t1, 8
@@found:
    la      t5, movie_vars
    sw      t3, V_NEXT(t5)
    sw      zero, V_LOAD(t5)
    sw      zero, V_START(t5)
    sw      zero, V_END(t5)
    sw      zero, V_TEXT(t5)
    sw      zero, V_ON(t5)
    lw      t2, 0(t4)
    nop
    xor     t2, t2, t0
    sltiu   t2, t2, 1           ; the first row is the opening
    sw      t2, V_CARD(t5)
    addiu   sp, sp, -0x28
    j       0x80065850
    sw      s0, 0x10(sp)

; In place of three instructions that read the new frame's number into v0; keeps the rest.
movie_number:
    lw      v0, 0x14(sp)
    lui     at, hi(movie_vars + V_LOAD)
    lw      v0, 8(v0)
    nop
    jr      ra
    sw      v0, lo(movie_vars + V_LOAD)(at)

; In place of DecDCTin(a0, a1): the last frame read starts to be shown, the one before is through.
movie_frame:
    addiu   sp, sp, -0x20
    sw      ra, 0x10(sp)
    sw      a0, 0x14(sp)
    sw      a1, 0x18(sp)
    sw      s0, 0x1C(sp)
    la      s0, movie_vars
    lw      t0, V_LOAD(s0)
    lw      t1, V_CARD(s0)
    li      t2, 1
    bne     t1, t2, @@next
    sw      t0, V_NOW(s0)
    li      t2, 2
    sw      t2, V_CARD(s0)
    lw      a0, MOVIE
    li      t0, MOVIE_BLOCK + W_CARD
    addu    a0, a0, t0
    lw      a1, card_ptr
    jal     0x8005A61C          ; unpack
    nop
@@next:
    lw      t0, V_NOW(s0)
    lw      t1, V_END(s0)
    lw      t2, V_NEXT(s0)
    slt     t3, t0, t1
    bnez    t3, @@current
    nop
    sw      zero, V_ON(s0)      ; the current one is over
    sw      zero, V_TEXT(s0)
    beqz    t2, @@done
    nop
    lbu     t3, 0(t2)
    lbu     t4, 1(t2)
    addiu   t2, t2, 2
    beqz    t4, @@done          ; end of the list: V_NEXT stays on it
    addu    t3, t3, t1
    addu    t4, t4, t3
    sw      t3, V_START(s0)
    sw      t4, V_END(s0)
    sw      t2, V_TEXT(s0)
@@text:
    lbu     t3, 0(t2)
    addiu   t2, t2, 1
    bnez    t3, @@text
    nop
    b       @@next
    sw      t2, V_NEXT(s0)
@@current:
    lw      t1, V_START(s0)
    lw      a0, V_TEXT(s0)
    slt     t1, t0, t1
    bnez    t1, @@done          ; not yet
    nop
    beqz    a0, @@done          ; drawn
    nop
    jal     subtitle
    sw      zero, V_TEXT(s0)
    li      t0, 1
    sw      t0, V_ON(s0)
@@done:
    lw      ra, 0x10(sp)
    lw      a0, 0x14(sp)
    lw      a1, 0x18(sp)
    lw      s0, 0x1C(sp)
    j       0x8007D9C0
    addiu   sp, sp, 0x20

; Draw the text a0 into the bitmaps: characters, 0A next line, 1F nn cursor to pixel nn.
subtitle:
    addiu   sp, sp, -0x20
    sw      ra, 0x10(sp)
    sw      s1, 0x14(sp)
    sw      s2, 0x18(sp)
    sw      s3, 0x1C(sp)
    move    s1, a0
    lw      a3, MOVIE
    li      t0, MOVIE_BLOCK
    addu    a3, a3, t0          ; the bitmaps
    move    t0, a3
    addiu   t1, a3, 2 * SUB_ROWS * 32
@@clear:
    sw      zero, 0(t0)
    addiu   t0, t0, 4
    bne     t0, t1, @@clear
    nop
    li      s2, 8               ; x
    li      s3, 1               ; y
@@next:
    lbu     a0, 0(s1)
    addiu   s1, s1, 1
    beqz    a0, @@end
    li      t0, 0x0A
    beq     a0, t0, @@line
    li      t0, XPOS
    beq     a0, t0, @@xpos
    li      t0, 0x20
    beq     a0, t0, @@space
    nop
    jal     glyph_in            ; t8 = glyph, t7 = its advance
    li      t0, 2
    li      t6, 1               ; row of the glyph + 1
    addiu   t0, s2, -1          ; the outline begins a pixel to the left
    andi    t9, t0, 7
    srl     t0, t0, 3
    sll     t1, s3, 5
    addu    t0, t0, t1
    addu    a0, a3, t0          ; byte of the row in the first bitmap
@@row:
    addu    t0, t8, t6
    lbu     t0, 0(t0)
    li      t5, 14
    beqz    t0, @@next_row
    subu    t5, t5, t9
    sll     t1, t0, 1
    sllv    a1, t1, t5          ; the letter, 24 bits from that byte on
    jal     put_bits
    addiu   a2, a0, W_INK
    sll     t1, t0, 1
    or      t1, t1, t0
    sll     t2, t0, 2
    or      t1, t1, t2          ; a pixel wider on both sides
    sllv    a1, t1, t5
    jal     put_bits
    addiu   a2, a0, W_EDGE - 32 ; and on the rows above and below
    jal     put_bits
    addiu   a2, a0, W_EDGE
    jal     put_bits
    addiu   a2, a0, W_EDGE + 32
@@next_row:
    addiu   t6, t6, 1
    slti    t0, t6, GLYPH
    bnez    t0, @@row
    addiu   a0, a0, 32
    b       @@next
    addu    s2, s2, t7
@@space:
    b       @@next
    addiu   s2, s2, SPACE_SMALL
@@line:
    b       @@next
    addiu   s3, s3, SUB_PITCH
@@xpos:
    lbu     s2, 0(s1)
    b       @@next
    addiu   s1, s1, 1
@@end:
    lw      ra, 0x10(sp)
    lw      s1, 0x14(sp)
    lw      s2, 0x18(sp)
    lw      s3, 0x1C(sp)
    jr      ra
    addiu   sp, sp, 0x20

; Set the 24 bits a1 at a2. Uses t2-t4.
put_bits:
    lbu     t2, 0(a2)
    srl     t3, a1, 16
    or      t2, t2, t3
    sb      t2, 0(a2)
    lbu     t2, 1(a2)
    srl     t3, a1, 8
    or      t2, t2, t3
    sb      t2, 1(a2)
    lbu     t2, 2(a2)
    nop
    or      t2, t2, a1
    jr      ra
    sb      t2, 2(a2)

; In place of LoadImage(a0 = rectangle, a1 = pixels), from the decoder's interrupt: a strip on its way to the screen.
movie_column:
    addiu   sp, sp, -0x28
    sw      ra, 0x10(sp)
    sw      a0, 0x14(sp)
    sw      a1, 0x18(sp)
    lhu     t0, 0(a0)
    li      t1, 24
    divu    t0, t1              ; 24 words of the screen's memory are 16 pixels
    la      t9, movie_vars
    lw      a3, MOVIE
    li      t0, MOVIE_BLOCK
    addu    a3, a3, t0
    lw      t0, V_ON(t9)
    mflo    a2                  ; number of the strip
    beqz    t0, @@card
    sll     t1, a2, 1
    addu    t1, a3, t1          ; its two bytes in the bitmaps
    li      t0, SUB_Y * STRIDE
    addu    t2, a1, t0
    li      t3, SUB_ROWS
@@row:
    lbu     t4, W_EDGE(t1)
    lbu     t5, W_EDGE + 1(t1)
    sll     t4, t4, 8
    or      t4, t4, t5
    beqz    t4, @@next_row
    lbu     t5, W_INK(t1)
    lbu     t6, W_INK + 1(t1)
    sll     t5, t5, 8
    or      t5, t5, t6
    sll     t4, t4, 16          ; the next pixel is bit 31
    sll     t5, t5, 16
    move    t6, t2
@@pixel:
    bgez    t4, @@next_pixel
    sra     t7, t5, 31
    andi    t7, t7, 0xF0        ; white letters, black outline
    sb      t7, 0(t6)
    sb      t7, 1(t6)
    sb      t7, 2(t6)
@@next_pixel:
    sll     t4, t4, 1
    sll     t5, t5, 1
    bnez    t4, @@pixel
    addiu   t6, t6, 3
@@next_row:
    addiu   t1, t1, 32
    addiu   t3, t3, -1
    bnez    t3, @@row
    addiu   t2, t2, STRIDE
@@card:
    lw      t0, V_CARD(t9)
    lw      t1, V_NOW(t9)
    li      t2, 2
    bne     t0, t2, @@send
    addiu   t0, t1, -CARD_FIRST
    sltiu   t0, t0, CARD_LAST - CARD_FIRST + 1
    beqz    t0, @@send
    sll     t0, a2, 4
    addiu   t0, t0, -CARD_X     ; the strip's first pixel, counted from the card's
    addiu   t2, t0, 16
    slti    t3, t2, CARD_W + 1
    bnez    t3, @@right
    nop
    li      t2, CARD_W
@@right:
    move    t3, zero            ; bytes to leave out on the left
    bgez    t0, @@left
    nop
    subu    t3, zero, t0
    move    t0, zero
@@left:
    subu    t2, t2, t0          ; pixels a row
    blez    t2, @@send
    nop
    jal     card_strip
    nop
@@send:
    lw      ra, 0x10(sp)
    lw      a0, 0x14(sp)
    lw      a1, 0x18(sp)
    j       0x8007B1CC
    addiu   sp, sp, 0x28

; The part of the title in a strip. a1 = strip, a3 = bitmaps, t0 = first column of the card, t1 = frame, t2 = columns,
; t3 = pixels of the strip in front of them.
;   up to CARD_CLEAN    the crystal ball alone: keep a copy
;   up to CARD_FADE     the kana fade in: put the copy over them
;   then                shield and title fade in within 5 frames, the English title with them
card_strip:
    addiu   sp, sp, -0x20
    sw      s0, 0x10(sp)
    sw      s1, 0x14(sp)
    sw      s2, 0x18(sp)
    sll     t4, t3, 1
    addu    t3, t4, t3
    addu    t3, t3, a1
    addiu   a0, t3, CARD_Y * STRIDE     ; pixels of the strip
    li      t4, W_CARD
    addu    s1, a3, t4                  ; colours
    addiu   t5, s1, 192
    addu    t5, t5, t0                  ; the title
    sll     t4, t0, 1
    addu    t4, t4, t0
    addu    t4, t4, a3
    addiu   t6, t4, W_BALL              ; the copy
    li      s2, CARD_H
    addiu   t7, t1, -CARD_CLEAN
    addiu   t8, t1, -CARD_FADE          ; how much of the title shows, of 256
    bgez    t8, @@some
    slti    t0, t8, 5
    move    t8, zero
@@some:
    bnez    t0, @@part
    nop
    li      t8, 5
@@part:
    li      t0, 205
    mult    t8, t0
    mflo    t8
    srl     t8, t8, 2
@@row:
    move    s0, t2
@@pixel:
    bgtz    t7, @@draw
    lbu     v0, 0(t5)
    lbu     t0, 0(a0)                   ; copy
    lbu     t1, 1(a0)
    lbu     t3, 2(a0)
    sb      t0, 0(t6)
    sb      t1, 1(t6)
    b       @@next
    sb      t3, 2(t6)
@@draw:
    nop
    beqz    v0, @@next
    addiu   v0, v0, -2
    sll     t0, v0, 1
    addu    v1, t0, v0
    addu    v1, v1, s1                  ; the title's colour here
    li      t9, 3
@@channel:
    lbu     t0, 0(t6)
    bltz    v0, @@put                   ; the ball
    lbu     t1, 0(v1)
    nop
    subu    t1, t1, t0
    mult    t1, t8
    mflo    t1
    sra     t1, t1, 8
    addu    t0, t0, t1
@@put:
    sb      t0, 0(a0)
    addiu   a0, a0, 1
    addiu   t6, t6, 1
    addiu   t9, t9, -1
    bnez    t9, @@channel
    addiu   v1, v1, 1
    addiu   a0, a0, -3
    addiu   t6, t6, -3
@@next:
    addiu   a0, a0, 3
    addiu   t6, t6, 3
    addiu   s0, s0, -1
    bnez    s0, @@pixel
    addiu   t5, t5, 1
    sll     t0, t2, 1                   ; to the next row
    addu    t0, t0, t2
    subu    a0, a0, t0
    addiu   a0, a0, STRIDE
    subu    t6, t6, t0
    addiu   t6, t6, CARD_W * 3
    subu    t5, t5, t2
    addiu   s2, s2, -1
    bnez    s2, @@row
    addiu   t5, t5, CARD_W
    lw      s0, 0x10(sp)
    lw      s1, 0x14(sp)
    lw      s2, 0x18(sp)
    jr      ra
    addiu   sp, sp, 0x20

.align 4
movie_vars:
    .fill   0x20
card_ptr:                       ; the title's pixels, packed; filled in by tools/engine.py, as the table
    .word   0
movie_table:                    ; {place on the disc, first subtitle} of each movie, then a row of zeros
    .fill   8 * (MOVIES + 1)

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
