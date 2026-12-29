// Draw controller prompts and the selection ring, then restore GL state.
static void (*begin)(I),(*end)(void),(*color)(U,U,U),(*vertex)(float,float),(*width)(float),(*use)(I);
static void *gl(const char *s){return API(0x772178,void*(*)(void*,const char*))(API(0x7723b8,void*(*)(const char*))("opengl32.dll"),s);}
#define GL(name,signature) ((void(*)signature)gl("gl" #name))
static void line(float a,float b,float c,float d){vertex(a,b);vertex(c,d);}
static void disk(float x,float y,float r,I type){
 float dx=r,dy=0;
 begin(type);
 for(int i=0;i<32;i++){vertex(x+dx,y+dy);float q=.980785f*dx-.1950903f*dy;dy=.1950903f*dx+.980785f*dy;dx=q;}
 end();
}
static void icon(float a,float b,int i){
 color(12,23,33);disk(a,b,17,9);
 if(i==0){if(ps)color(134,191,255);else color(110,233,145);}
 if(i==1)color(255,129,123);
 if(i==2){if(ps)color(255,167,222);else color(115,181,255);}
 if(i==3){if(ps)color(100,255,205);else color(255,217,95);}
 float l=8;
 if(!ps){disk(a,b,13,9);color(23,31,37);l=6;}
 if(ps&&i==1){disk(a,b,9,2);return;}
 begin(1);
 if((ps&&i==0)||(!ps&&i==2)){line(a-l,b-l,a+l,b+l);line(a-l,b+l,a+l,b-l);}
 else if(ps&&i==2){line(a-l,b-l,a+l,b-l);line(a+l,b-l,a+l,b+l);line(a-l,b+l,a+l,b+l);line(a-l,b-l,a-l,b+l);}
 else if((ps&&i==3)||(!ps&&i==0)){line(a-l,b+l,a,b-l);line(a,b-l,a+l,b+l);if(ps)line(a-l,b+l,a+l,b+l);else line(a-4,b+2,a+4,b+2);}
 else if(i==1){
  line(a-5,b-7,a-5,b+7);for(int j=-1;j<=1;j++)line(a-5,b+7*j,a+3,b+7*j);
  for(int j=0;j<2;j++){float y=b-7+7*j;line(a+3,y,a+6,y+3);line(a+6,y+3,a+3,y+7);}
 }else{line(a-l,b-l,a,b);line(a+l,b-l,a,b);line(a,b,a,b+l);}
 end();
}
#include "labels.h"
static void quad(float x1,float y1,float x2,float y2){
 vertex(x1,y1);vertex(x2,y1);vertex(x2,y2);vertex(x1,y2);
}
static void hint(float xx,float yy,int i,int w){
 color(13,26,40);begin(7);quad(xx-18,yy-20,xx+80,yy+20);end();
 icon(xx,yy,i);
 color(249,243,214);begin(7);
 const U *t=words[w];
 while(*t!=255){float l=xx+21+t[0],u=yy-14+t[1];quad(l,u,xx+21+t[2],u+1.07f);t+=3;}
 end();
}
static void drawHUD(int selected){
 static int init;
 if(!init){
  begin=gl("glBegin");end=gl("glEnd");color=gl("glColor3ub");vertex=gl("glVertex2f");width=gl("glLineWidth");
  use=API(0x772590,void*(*)(const char*))("glUseProgram");init=1;
 }
 if(!begin||!end||!vertex||!width||!color||!use)return;
 int pr=0;GL(GetIntegerv,(I,int*))(0x8b8d,&pr);
 GL(PushAttrib,(I))(0xfffff);use(0);
 GL(Disable,(I))(0xde1);GL(Disable,(I))(0xb71);GL(Disable,(I))(0xb44);GL(Disable,(I))(0xc11);GL(Disable,(I))(0xb50);GL(Disable,(I))(0xbe2);GL(Disable,(I))(0xb90);
 GL(Viewport,(int,int,int,int))(0,0,wid,hei);
 GL(MatrixMode,(I))(0x1701);GL(PushMatrix,(void))();GL(LoadIdentity,(void))();
 GL(Ortho,(double,double,double,double,double,double))(0,dw,dh,0,-1,1);
 GL(MatrixMode,(I))(0x1700);GL(PushMatrix,(void))();GL(LoadIdentity,(void))();
 float thick=clampf(hei/dh*2.6f,2,7);
 width(thick);
 float cx=dw*.5f;
 float cy=(selected&&y<85&&absf(x-cx)<190)?dh-43:28;
 int fighting=game&&priority<=2;
 float left=cx-(fighting?177:73);
 hint(left,cy,0,aim?4:(game&&priority==2?5:0));
 hint(left+102,cy,1,1);
 if(fighting){hint(left+204,cy,2,2);hint(left+306,cy,3,3);}
 if(selected){
  width(thick+3);color(18,23,36);disk(x,y,28,2);
  width(thick);color(255,223,68);disk(x,y,28,2);
  if(active&&!aim){icon(x+((x>dw-80)?-30:30),y+((y<70)?30:-30),0);}
  if(aim||!active){begin(1);line(x-9,y,x+9,y);line(x,y-9,x,y+9);end();}
 }
 GL(PopMatrix,(void))();GL(MatrixMode,(I))(0x1701);GL(PopMatrix,(void))();use(pr);GL(PopAttrib,(void))();
}
