// Spatial navigation, modal priority and input ownership for Vengeance.
typedef struct {U* id;float x,y;int kind;} Item;
static Item list[180];
static int total,priority,game,mapScene,mainMenu;
static U* root,*active,*lastScene;
static int current,ps,shown,aim,activeIndex,source,prevButtons;
static float x,y;
static I last,remember,blockUntil,repeatAt;
static int lastDir,pending,dragging;
static U *HW;
static I mouseUpAt;
static int mask,precision;
static I lastAccept;
static U filtered[16][32];
static float filteredAxis[16][8];
static int exact(char* a,const char* s){while(*s && *a==*s){s++;a++;}return !*s&&(*a=='@'||!*a);}
static float absf(float v){return v<0?-v:v;}
static float clampf(float v,float l,float h){return v<l?l:v>h?h:v;}
static void add(U*o,float x,float y,int pr,int kind){
 if(pr<priority||x<3||x>dw-3||y<3||y>dh-3)return;
 if(pr>priority){priority=pr;total=0;}
 if(total<180){list[total++]=(Item){o,x,dh-y,kind};}
}
static void collect(U*o,Box p,int depth,int level){
 if(!o||!o[0x201]||depth>17)return;
 Box t=child(o,p);char* nm=nameOf(o);
 float w=F(o,0x84)*t.sx,h=F(o,0x88)*t.sy;
 float a=t.x+w*.5f,b=t.y+h*.5f;
 if(has(nm,"SlotsMenu"))level=3;
 if(has(nm,"StageBriefing"))level=4;
 if(has(nm,"MenuBackgroundPC")||has(nm,"Options")||has(nm,"Popup")||has(nm,"PopUp")||has(nm,"Pause")||has(nm,"Dialog")||has(nm,"Notification")||has(nm,"Room")||has(nm,"Victory")||has(nm,"Defeat"))level=7;
 if(exact(nm,"KRButton")||exact(nm,"KRMenuButton")){
  if(mainMenu&&level==1&&w>300)b+=37;
  if(w>21&&w<dw*.7f && h>13&&h<dh*.74f){
   int type=level==4&&w>120&&h>50?8:1;
   if(level==7 && w>120 && a>dw*.55f && b<dh*.55f)type=9;
   add(o,a,b,mapScene&&level==1?2:level,type);
  }
 }else if(exact(nm,"KRUIMapFlag"))add(o,a,b+15,2,2);
 else if(exact(nm,"KRTower"))add(o,a,b,2,3);
 else if(exact(nm,"KRQuickMenuItem"))add(o,a,b,6,4);
 else if(exact(nm,"KRUIMapStageBriefingModeButton"))add(o,a,b,4,5);
 U** beg=(U**)PTR(o,0x178),**end=(U**)PTR(o,0x180);
 if(end-beg>4000||beg>end)return;
 for(;beg!=end;++beg)collect(*beg,t,depth+1,level);
}
static void placeCursor(void){
 int point[2]={(int)(x*wid/dw+.5f),(int)(y*hei/dh+.5f)};
 if(HW==API(0x7727b8,U*(*)(void))() && API(0x7728b0,int(*)(void*,int*))(HW,point))
  API(0x7728d0,int(*)(int,int))(point[0],point[1]);
}
static void send(int msg,int down){
 int X=(int)(x*wid/dw+.5f),Y=(int)(y*hei/dh+.5f);
 API(0x772860,L(*)(U*,I,Q,L))(HW,msg,down,X+(Y<<16));
}
static int nearest(float dx,float dy){
 int hit=-1;float best=1e15f,ox=x,oy=y;
 int dir=dx!=0||dy!=0;
 if(dir&&priority==6){
  ox=oy=0;
  for(int i=0;i<total;i++){ox+=list[i].x;oy+=list[i].y;}
  if(total){ox/=total;oy/=total;}
 }
 for(int i=0;i<total;i++){
  float u=list[i].x-ox,v=list[i].y-oy;
  float d=u*u+v*v;
  if(dir){
   float dot=u*dx+v*dy;
   if(dot<3||dot*dot<.13f*d*(dx*dx+dy*dy))continue;
   float cr=dx*v-dy*u;
   d+=7*cr*cr;
  }else if(list[i].kind>=8)d-=1e8f;
  else if(list[i].kind==2)d-=1e7f;
  else if(priority==3)d=list[i].y;
  else if(mainMenu&&priority<3)d=absf(list[i].x-dw*.5f)+absf(list[i].y-dh*.84f);
  if(d<best){best=d;hit=i;}
 }
 return hit;
}
static void moveTo(int i){
 if(i<0||i>=total)return;
 x=list[i].x;y=list[i].y;active=list[i].id;send(512,0);
}
static int sony(int id){
 U* j=base+0xbb9478+id*168;
 if(INT(j,0x48)==0x35306334)return 1;
 U *n=PTR(j,0x38);return n&&(INT(n,0)==0x6c617544||INT(n,0)==0x65726957);
}
__declspec(dllexport) U* buttons(int i,int* n){
 if(!base||i<0||i>=16){*n=0;return 0;}
 U*raw=((U*(*)(int,int*))(base+0xca1000))(i,n);
 if(!raw||!mask||*n>32)return raw;
 U *q=filtered[i];
 for(int k=0;k<*n;k++)q[k]=raw[k];
 q[0]=0;q[8]=0;q[9]=0;
 if(mask==2){q[1]=0;for(int k=10;k<14;k++)q[k]=0;}
 return q;
}
__declspec(dllexport) float* axes(int i,int *n){
 if(!base||i<0||i>=16){*n=0;return 0;}
 float* p=((float*(*)(int,int*))(base+0xca12b7))(i,n);
 if(!mask||!p||*n>8)return p;
 for(int k=0;k<*n;k++)filteredAxis[i][k]=(k<2?0:p[k]);
 return filteredAxis[i];
}
static void drawHUD(int selected);
static void control(U* scene){
 if(!HW||HW!=API(0x7727b8,U*(*)(void))()||wid<640||wid<hei||dw<200||dh<100){mask=0;shown=0;active=0;prevButtons=0;return;}
 char* nm=nameOf(scene);
 game=exact(nm,"KRGameplayScene");mapScene=exact(nm,"KRMapScene");mainMenu=exact(nm,"KRMainScreen");
 if(!(mainMenu||game||mapScene)){mask=0;shown=0;active=0;return;}
 I now=TICKS();
 if(lastScene!=scene){
  lastScene=scene;active=0;aim=0;current=-1;x=dw*.5f;y=dh*.5f;lastDir=0;pending=0;blockUntil=now+280;
 }
 float dt=clampf((now-last)*.001f,0,.04f);last=now;
 int bits=0,any=0,best=-1,nPads=0;
 float X=0,Y=0,R=0;
 for(int i=0;i<16;i++){
  U* j=base+0xbb9478+168*i;
  if(!INT(j,0))continue;
  int n=0,l=0;
  U*q=((U*(*)(int,int*))(base+0xca1000))(i,&n);
  float*axes=((float*(*)(int,int*))(base+0xca12b7))(i,&l);
  if(!q||!axes||l<2||n<10)continue;
  int u=0;
  for(int k=0;k<n&&k<14;k++)u|=(q[k]==1)<<k;
  int moving=absf(axes[0])>.23f||absf(axes[1])>.23f||(l>=4&&absf(axes[3])>.28f);
  int a=u||moving,sp=sony(i),score=a*32+!!u*5+sp+(i==activeIndex)*2;
  nPads++;
  if(score>best){best=score;source=i;bits=u;any=a;X=axes[0];Y=axes[1];R=l>=4?axes[3]:0;}
 }
 if(!nPads){if(pending){pending=0;send(514,0);}mask=0;shown=0;active=0;prevButtons=0;return;}
 if(any||!INT(base+0xbb9478+activeIndex*168,0)){ps=sony(source);activeIndex=source;shown=1;remember=now;}
 if(now-remember>12000)shown=0;
 if(pending&&(int)(now-mouseUpAt)>=0){pending=0;send(514,0);}
 int press=bits&~prevButtons;prevButtons=bits;
 if(!any&&!shown){mask=1;lastDir=0;return;}
 total=0;priority=1;collect(scene,(Box){0,0,1,1},0,1);
 mask=(priority>=3||!game)?2:1;
 if(priority!=current){current=priority;active=0;aim=0;precision=0;lastDir=0;
  if(shown && total && priority!=6 && !pending)moveTo(nearest(0,0));
 }
 int k=-1;
 for(int i=0;i<total;i++)if(list[i].id==active){k=i;x=list[i].x;y=list[i].y;break;}
 if(k<0)active=0;
 if(priority==6 && active && (x<3||x>dw-3||y<3||y>dh-3))active=0;
 if(press&2){active=0;aim=0;precision=0;if(mask==2){
  API(0x772860,L(*)(U*,I,Q,L))(HW,256,27,0x10001);
  API(0x772860,L(*)(U*,I,Q,L))(HW,257,27,0xc0010001);
 }}
 if(game&&priority==2&&(press&(0x3c00|0x30))){aim=1;active=0;}
 int dx=(X>.42f)-(X<-.42f),dy=(Y>.42f)-(Y<-.42f);
 if(mask==2 && (bits&0x3c00)){dx=!!(bits&0x800)-!!(bits&0x2000);dy=!!(bits&0x1000)-!!(bits&0x400);}
 int dir=dx||dy?5+dx+dy*3:0;
 if(bits&256)precision=1;
 if(dir&&!(bits&256)&&!aim)precision=0;
 int manual=precision||aim||!total;
 if(!dir)lastDir=0;
 if(mapScene && priority<=2 && absf(R)>.65f && !(bits&1) && !pending && now-lastAccept>480){
  active=0;x=dw*.5f;y=(R<0?3:dh-3);send(512,0);dragging=1;
 }else if(dragging){dragging=0;y=dh*.5f;send(512,0);}

 if((int)(now-blockUntil)>=0){
  if(press&512){aim=0;precision=0;manual=0;moveTo(nearest(0,0));}
  if(manual && (absf(X)>.19f||absf(Y)>.19f)){
   active=0;float rate=dh*dt*((bits&256)?.48f:.95f);
   x=clampf(x+rate*X*absf(X),2,dw-2);y=clampf(y+rate*Y*absf(Y),2,dh-2);
   send(512,0);
  }else if(!manual&&dir&&(lastDir!=dir||(priority!=6&&(int)(now-repeatAt)>=0))){
   int sel=nearest(dx,dy);
   if(!active && priority!=6)sel=nearest(0,0);
   if(sel>=0)moveTo(sel);
   repeatAt=now+(lastDir==dir?260:440);lastDir=dir;
  }
  if((press&1)&&now-lastAccept>320){lastAccept=now;
   if(!active&&!manual)moveTo(nearest(0,0));
   if(active||manual){
    placeCursor();send(512,0);send(513,1);pending=1;mouseUpAt=now+60;
    blockUntil=now+250;aim=0;
   }
  }
 }
 if(shown)drawHUD(active||manual);
}
