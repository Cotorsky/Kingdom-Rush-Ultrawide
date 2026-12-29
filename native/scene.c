// Cocos2d viewport and scene access for Windows Steam build 22944017 only.
typedef unsigned char U;typedef unsigned long long Q;typedef unsigned int I;typedef unsigned short H;typedef long long L;
#define PTR(o,n) (*(U**)((o)+(n)))
#define F(o,n) (*(float*)((o)+(n)))
#define INT(o,n) (*(int*)((o)+(n)))
#define API(off,type) ((type)PTR(base,off))
#define TICKS() API(0x7722a0,I(*)(void))()
typedef struct {int x,y,w,h;} Rect;
typedef struct {float x,y,sx,sy;} Box;
static U* base;
static int wid,hei;
static float dw,dh;
static char* nameOf(U* o){
 U* vt=PTR(o,0);if(vt<base+0x772000||vt>=base+0xb34000)return "";
 U* mt=PTR(vt,-8);if(mt<base+0x772000||mt>=base+0xb34000||INT(mt,0)!=1)return "";
 I r=INT(mt,12);if(r<0x772000||r>=0xbc1000)return "";
 return (char*)(base+r+20);
}
static int has(char* a,const char* s){ for(;*a && *a!='@';a++){int i=0;while(s[i]&&a[i]==s[i])i++;if(!s[i])return 1;}return 0; }
static Box child(U* o,Box p){
 float sx=p.sx*F(o,0x48),sy=p.sy*F(o,0x4c);
 float x=p.x+F(o,0x54)*p.sx-F(o,0x74)*sx;
 float y=p.y+F(o,0x58)*p.sy-F(o,0x78)*sy;
 if(o[0x202]){x+=F(o,0x74)*p.sx;y+=F(o,0x78)*p.sy;}
 return (Box){x,y,sx,sy};
}
#include "pad.c"
#include "hud.c"
__declspec(dllexport) void frame(U* image,U* window){
 base=image;
 U* d=PTR(base,0xbbb4a0);
 if(!d)return;
 U* scene=PTR(d,0x150);if(!scene)return;
 dw=F(d,0x190);dh=F(d,0x194);
 Rect r;
 U* hwnd=PTR(window,0x348);
 if(!API(0x7728e0,int(*)(U*,Rect*))(hwnd,&r))return;
 wid=r.w;hei=r.h;HW=hwnd;control(scene);
}
