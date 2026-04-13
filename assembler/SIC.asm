        JSUB    READ
READ    LDX     ZERO
RLOOP   TD      INDEV
        JEQ     RLOOP
        RESW    1
        RESB    3
        RD      INDEV
        STCH    RECORD,X
        RESB    5
        TIX     K100
        JLT     RLOOP
        RSUB
INDEV   BYTE    X'F1'
RECORD  RESB    100
ZERO    WORD    0
K100    WORD    100
        END
