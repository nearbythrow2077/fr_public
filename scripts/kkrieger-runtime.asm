; This file is distributed under a BSD license. See ../genthree/LICENSE.txt.
; Small x86 runtime for the archived game, which supplies its own startup/heap.
; memcpy, memset and ftol2 are adapted from genthree/introasm.asm in this tree.
; The other helpers implement the MSVC x87 intrinsic ABI directly. In particular,
; MSVC 19.29 emits fld y / fld x / call __CIatan2 for atan2(y,x): ST0=x, ST1=y.
; ABI reference: https://learn.microsoft.com/en-us/cpp/c-runtime-library/ciatan2
; The x87 transcendental instructions are sufficient for the game's input ranges;
; these entry points do not implement CRT errno or software range reduction.

bits 32
section .text

global _memcpy
_memcpy:
    push esi
    push edi
    lea ecx, [esp+12]
    mov edi, [ecx]
    mov eax, edi
    mov esi, [ecx+4]
    mov ecx, [ecx+8]
    rep movsb
    pop edi
    pop esi
    ret

global _memset
_memset:
    push edi
    lea ecx, [esp+8]
    mov edi, [ecx]
    push edi
    mov al, [ecx+4]
    mov ecx, [ecx+8]
    rep stosb
    pop eax
    pop edi
    ret

global _memcmp
_memcmp:
    push esi
    push edi
    mov esi, [esp+12]
    mov edi, [esp+16]
    mov ecx, [esp+20]
    xor eax, eax
    test ecx, ecx
    jz .done
    repe cmpsb
    je .done
    movzx eax, byte [esi-1]
    movzx edx, byte [edi-1]
    sub eax, edx
.done:
    pop edi
    pop esi
    ret

global __ftol2
global __ftol2_sse
__ftol2:
__ftol2_sse:
    push ebp
    mov ebp, esp
    sub esp, 20h
    and esp, -16
    fld st0
    fst dword [esp+18h]
    fistp qword [esp+10h]
    fild qword [esp+10h]
    mov edx, dword [esp+18h]
    mov eax, dword [esp+10h]
    test eax, eax
    je .int_qnan_or_zero
.not_int_qnan:
    fsubp st1, st0
    test edx, edx
    jns .positive
    fstp dword [esp]
    mov ecx, [esp]
    xor ecx, 80000000h
    add ecx, 7fffffffh
    adc eax, 0
    mov edx, dword [esp+14h]
    adc edx, 0
    jmp short .exit
.positive:
    fstp dword [esp]
    mov ecx, dword [esp]
    add ecx, 7fffffffh
    sbb eax, 0
    mov edx, dword [esp+14h]
    sbb edx, 0
    jmp short .exit
.int_qnan_or_zero:
    mov edx, dword [esp+14h]
    test edx, 7fffffffh
    jne .not_int_qnan
    fstp dword [esp+18h]
    fstp dword [esp+18h]
.exit:
    leave
    ret

global __CIcos
__CIcos:
    fcos
    ret

global __CIsin
__CIsin:
    fsin
    ret

global __CIsqrt
__CIsqrt:
    fsqrt
    ret

global __CIatan
__CIatan:
    fld1
    fpatan
    ret

global __CIatan2
__CIatan2:
    fpatan
    ret

global __CIlog
__CIlog:
    fldln2
    fxch st1
    fyl2x
    ret
