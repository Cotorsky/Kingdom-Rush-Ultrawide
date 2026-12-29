### dualsense 49a77a
 push rbx
 push rsi
 sub rsp,0x28
 mov ebx,ecx
 mov rsi,rdx
 call 0x47fe30
 test rax,rax
 jz done
 cmp dword ptr [rsi],18
 jb done
 imul r8d,ebx,0xa8
 lea r10,[0xbb9478]
 add r10,r8
 cmp dword ptr [r10+0x48],0x35306334
 je sony
 mov r9,[r10+0x38]
 test r9,r9
 jz done
 cmp dword ptr [r9],0x6c617544
 je sony
 cmp dword ptr [r9],0x65726957
 jne done
sony:
 mov r10d,[rsi]
 cmp r10d,24
 ja done
 mov dword ptr [rsi],14
 lea r9,[0xbc1200]
 shl ebx,4
 add r9,rbx
 mov dl,[rax+1]
 mov [r9],dl
 mov dl,[rax+2]
 mov [r9+1],dl
 mov dl,[rax]
 mov [r9+2],dl
 mov edx,[rax+3]
 mov [r9+3],edx
 mov edx,[rax+8]
 mov [r9+6],edx
 mov edx,[rax+r10-4]
 mov [r9+10],edx
 mov rax,r9
done:
 add rsp,0x28
 pop rsi
 pop rbx
 ret
### launcher 0
 push rbx
 push rsi
 push r12
 sub rsp,0x60
 mov rsi,[rdi+0x348]
 call qword ptr [0x7727b8]
 cmp rax,rsi
 jne finish
 mov rcx,rsi
 lea rdx,[rsp+0x28]
 call qword ptr [0x7728e0]
 test eax,eax
 jz finish
 mov eax,[rsp+0x30]
 cmp eax,320
 jb finish
 imul eax,eax,5
 mov edx,[rsp+0x34]
 shl edx,2
 sub eax,edx
 add eax,4
 cmp eax,8
 ja finish
 xor ebx,ebx
 xor r12d,r12d
 scan:
 mov ecx,ebx
 lea rdx,[rsp+0x40]
 call GET_BUTTONS
 test rax,rax
 jz advance
 cmp dword ptr [rsp+0x40],10
 jb advance
 movzx ecx,byte ptr [rax+7]
 shl ecx,1
 or cl,[rax]
 or r12d,ecx
 mov ecx,ebx
 lea rdx,[rsp+0x40]
 call 0x47fd90
 test rax,rax
 jz advance
 cmp dword ptr [rsp+0x40],2
 jb advance
 movq xmm0,[rax]
 mov edx,0x41200000
 movd xmm1,edx
 shufps xmm1,xmm1,0
 mulps xmm0,xmm1
 cvttps2dq xmm0,xmm0
 movq [rsp+0x48],xmm0
 mov eax,[rsp+0x48]
 or eax,[rsp+0x4c]
 jz advance
 lea rcx,[rsp+0x38]
 call qword ptr [0x7728c0]
 mov rcx,rsi
 lea rdx,[rsp+0x38]
 call qword ptr [0x7728a8]
 mov ecx,[rsp+0x38]
 add ecx,[rsp+0x48]
 mov edx,[rsp+0x3c]
 add edx,[rsp+0x4c]
 mov eax,2
 cmp ecx,eax
 cmovl ecx,eax
 cmp edx,eax
 cmovl edx,eax
 mov eax,[rsp+0x30]
 sub eax,3
 cmp ecx,eax
 cmovg ecx,eax
 mov eax,[rsp+0x34]
 sub eax,3
 cmp edx,eax
 cmovg edx,eax
 mov [rsp+0x38],ecx
 mov [rsp+0x3c],edx
 mov rcx,rsi
 lea rdx,[rsp+0x38]
 call qword ptr [0x7728b0]
 mov ecx,[rsp+0x38]
 mov edx,[rsp+0x3c]
 call qword ptr [0x7728d0]
 advance:
 inc ebx
 cmp ebx,16
 jb scan
 lea rdx,[0xbc1310]
 mov eax,[rdx]
 mov [rdx],r12d
 test eax,eax
 jnz finish
 test r12d,r12d
 jz finish
 test r12d,2
 jnz play
 lea rcx,[rsp+0x38]
 call qword ptr [0x7728c0]
 mov rcx,rsi
 lea rdx,[rsp+0x38]
 call qword ptr [0x7728a8]
 mov eax,[rsp+0x38]
 mov edx,[rsp+0x3c]
 cmp eax,[rsp+0x30]
 jae play
 cmp edx,[rsp+0x34]
 jb hit
 play:
 imul eax,[rsp+0x34],9
 xor edx,edx
 mov ecx,10
 div ecx
 mov edx,eax
 imul eax,[rsp+0x30],3
 shr eax,2
 hit:
 shl edx,16
 or eax,edx
 mov ebx,eax
 mov rcx,rsi
 mov edx,0x200
 xor r8d,r8d
 mov r9d,ebx
 call qword ptr [0x772860]
 mov rcx,rsi
 mov edx,0x201
 mov r8d,1
 mov r9d,ebx
 call qword ptr [0x772860]
 mov rcx,rsi
 mov edx,0x202
 xor r8d,r8d
 mov r9d,ebx
 call qword ptr [0x772860]
 finish:
 add rsp,0x60
 pop r12
 pop rsi
 pop rbx
 mov rcx,[rdi+0x270]
 ret

### ps_axes 49a7db
 push rbx
 push rsi
 sub rsp,0x28
 mov ebx,ecx
 mov rsi,rdx
 call 0x47fd90
 test rax,rax
 jz done
 cmp dword ptr [rsi],6
 jne done
 imul r8d,ebx,0xa8
 lea r10,[0xbb9478]
 add r10,r8
 cmp dword ptr [r10+0x20],14
 jb done
 cmp dword ptr [r10+0x48],0x35306334
 je sony
 mov r9,[r10+0x38]
 test r9,r9
 jz done
 cmp dword ptr [r9],0x6c617544
 je sony
 cmp dword ptr [r9],0x65726957
 jne done
sony:
 lea r9,[0xbc1400]
 shl ebx,5
 add r9,rbx
 mov rdx,[rax]
 mov [r9],rdx
 mov edx,[rax+8]
 mov [r9+8],edx
 mov edx,[rax+20]
 mov [r9+12],edx
 mov rdx,[rax+12]
 mov [r9+16],rdx
 mov rax,r9
done:
 add rsp,0x28
 pop rsi
 pop rbx
 ret
