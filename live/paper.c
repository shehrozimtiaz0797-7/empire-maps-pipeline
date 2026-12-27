#include <stdint.h>
#include <stddef.h>
/* paper.py: puts paper pieces and their shadows on the picture. src: premultiplied RGBA, a: 0..256 */
void blend(uint8_t*d,int dw,const uint8_t*s,int w,int h,int x0,int y0,int a){
 for(int y=0;y<h;y++){uint8_t*p=d+((size_t)(y+y0)*dw+x0)*3;const uint8_t*q=s+(size_t)y*w*4;for(int x=0;x<w;x++,p+=3,q+=4){int A=q[3]*a>>8;if(!A)continue;for(int k=0;k<3;k++){int v=(q[k]*a>>8)+(p[k]*(255-A)+127)/255;p[k]=v>255?255:v;}}}}
/* s: 8-bit mask, one colour */
void shade(uint8_t*d,int dw,const uint8_t*s,int w,int h,int x0,int y0,int a,int r,int g,int b){
 for(int y=0;y<h;y++){uint8_t*p=d+((size_t)(y+y0)*dw+x0)*3;const uint8_t*q=s+(size_t)y*w;for(int x=0;x<w;x++,p+=3){int A=q[x]*a>>8;if(!A)continue;p[0]=(r*A+p[0]*(255-A))/255;p[1]=(g*A+p[1]*(255-A))/255;p[2]=(b*A+p[2]*(255-A))/255;}}}
