/* war.py: twelve empires fight for the map (LIVE "Empire War", 28 Dec 2026). One byte per cell: 255 sea, 0 nobody, 1 to 12 the empires. */
#include <stdint.h>
#include <string.h>
static int PC[256];static float PX[256],PY[256];void pairs(int*c,float*x,float*y){for(int i=0;i<256;i++){c[i]=PC[i];x[i]=PC[i]?PX[i]/PC[i]:0;y[i]=PC[i]?PY[i]/PC[i]:0;PC[i]=0;PX[i]=PY[i]=0;}}
static uint64_t S=88172645463325252ull; static inline uint64_t r64(void){S^=S<<13;S^=S>>7;S^=S<<17;return S;}
void seed(uint64_t s){S=s*2654435761ull+88172645463325252ull;for(int i=0;i<20;i++)r64();}
/* o: owner per cell (255 sea, 0 nobody), heat: when it was taken, pw: strength 0..1 table p[a*16+b] = chance a beats b (0..65535) */
void step(uint8_t*o,uint8_t*heat,const uint8_t*ter,int w,int h,const uint16_t*p,int n,int sea){
 static const int dx[8]={1,-1,0,0,1,1,-1,-1},dy[8]={0,0,1,-1,1,-1,1,-1};
 for(int q=0;q<n;q++){uint64_t r=r64();int x=1+(r&0xffff)*(w-2)/65536,y=1+((r>>16)&0xffff)*(h-2)/65536,i=y*w+x;if(o[i]==255)continue;
  if(((r>>32)&0xfff)<(unsigned)sea){int R=30;int X=x+(int)((r>>44)%(2*R+1))-R,Y=y+(int)((r>>52)%(2*R+1))-R;if(X<3||Y<3||X>=w-3||Y>=h-3)continue;int a=o[Y*w+X],b=o[i];if(a==255||a==0||a==b)continue;
    int mx=(x+X)/2,my=(y+Y)/2;if(o[my*w+mx]!=255)continue;if((r64()&0xffff)>=(b?p[a*16+b]:40000))continue;
    for(int v=-3;v<=3;v++)for(int u=-3;u<=3;u++)if(u*u+v*v<=10){int yy=y+v,xx=x+u;if(xx<1||yy<1||xx>=w-1||yy>=h-1)continue;int k=yy*w+xx;if(o[k]!=255&&o[k]!=a){o[k]=a;heat[k]=255;}}continue;}
  int d=(r>>32)>>12&7,j=(y+dy[d])*w+x+dx[d],a=o[j],b=o[i];if(a==255||a==0||a==b)continue;
  int k=0;for(int e=0;e<8;e++)k+=o[(y+dy[e])*w+x+dx[e]]==a;
  static const int f[9]={0,1200,9000,30000,52000,62000,65535,65535,65535};uint64_t z=r64();
  if((z&0xffff)>=(unsigned)f[k])continue;if(((z>>16)&0xffff)>=(b?p[a*16+b]:52000))continue;if(((z>>32)&0xff)<ter[i])continue;o[i]=a;heat[i]=b?255:90;if(b){PC[a*16+b]++;PX[a*16+b]+=x;PY[a*16+b]+=y;}}
}
void count(const uint8_t*o,int n,int*c){memset(c,0,16*sizeof(int));for(int i=0;i<n;i++)if(o[i]!=255)c[o[i]]++;}
