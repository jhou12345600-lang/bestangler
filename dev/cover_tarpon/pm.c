// Multi-scale PatchMatch inpainting (Wexler-style EM).
// usage: pm W H img.rgb hole.u8 allow.u8 out.rgb [minH] [sharp]
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define R 3
#define PS (2*R+1)
static float SHARP=0.35f;
typedef unsigned char u8;
typedef struct { int w,h; float *im; u8 *hole; u8 *valid; } Lvl;
static unsigned int rs=1234567;
static inline unsigned int rnd(){ rs^=rs<<13; rs^=rs>>17; rs^=rs<<5; return rs; }
static float *readf(const char*fn,int n){ FILE*f=fopen(fn,"rb"); u8*b=malloc(n); if(fread(b,1,n,f)!=(size_t)n) exit(2); fclose(f); float*o=malloc(n*sizeof(float)); for(int i=0;i<n;i++) o[i]=b[i]; free(b); return o; }
static u8 *readb(const char*fn,int n){ FILE*f=fopen(fn,"rb"); u8*b=malloc(n); if(fread(b,1,n,f)!=(size_t)n) exit(2); fclose(f); return b; }
static void down(Lvl*a,Lvl*b,u8*allowA,u8**allowB){
  b->w=(a->w+1)/2; b->h=(a->h+1)/2; int W=b->w,H=b->h;
  b->im=calloc(W*H*3,sizeof(float)); b->hole=calloc(W*H,1); *allowB=calloc(W*H,1);
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){ float s[3]={0,0,0}; int n=0,hh=0,al=1;
    for(int dy=0;dy<2;dy++)for(int dx=0;dx<2;dx++){ int X=2*x+dx,Y=2*y+dy; if(X>=a->w||Y>=a->h) continue; int i=Y*a->w+X;
      if(a->hole[i]) hh=1; if(!allowA[i]) al=0; if(!a->hole[i]){ for(int c=0;c<3;c++) s[c]+=a->im[i*3+c]; n++; } }
    int j=y*W+x; b->hole[j]=hh; (*allowB)[j]=al&&!hh; if(n) for(int c=0;c<3;c++) b->im[j*3+c]=s[c]/n; }
}
static void mkvalid(Lvl*l,u8*allow){ int W=l->w,H=l->h; l->valid=calloc(W*H,1);
  for(int y=R;y<H-R;y++)for(int x=R;x<W-R;x++){ int ok=1; for(int dy=-R;dy<=R&&ok;dy++)for(int dx=-R;dx<=R;dx++){ int i=(y+dy)*W+x+dx; if(l->hole[i]||!allow[i]){ok=0;break;} } l->valid[y*W+x]=ok; } }
static inline float pdist(Lvl*l,int px,int py,int qx,int qy,float best){
  int W=l->w; float d=0;
  for(int dy=-R;dy<=R;dy++){ int Y=py+dy; if(Y<0||Y>=l->h) continue; for(int dx=-R;dx<=R;dx++){ int X=px+dx; if(X<0||X>=W) continue;
    float*a=l->im+((size_t)Y*W+X)*3; float*b=l->im+((size_t)(qy+dy)*W+qx+dx)*3;
    float e0=a[0]-b[0],e1=a[1]-b[1],e2=a[2]-b[2]; d+=e0*e0+e1*e1+e2*e2; }
    if(d>best) return d; }
  return d; }
static int cmpf(const void*a,const void*b){ float x=*(const float*)a,y=*(const float*)b; return x<y?-1:x>y; }
int main(int argc,char**argv){
  int W=atoi(argv[1]),H=atoi(argv[2]); int N=W*H;
  Lvl L[12]; u8*AL[12]; int nl;
  L[0].w=W;L[0].h=H;L[0].im=readf(argv[3],N*3);L[0].hole=readb(argv[4],N);AL[0]=readb(argv[5],N);
  for(int i=0;i<N;i++){ L[0].hole[i]=L[0].hole[i]>127; AL[0][i]=AL[0][i]>127 && !L[0].hole[i]; }
  int minh=argc>7?atoi(argv[7]):110; if(argc>8) SHARP=atof(argv[8]);
  nl=1; while(L[nl-1].h>minh && nl<12){ down(&L[nl-1],&L[nl],AL[nl-1],&AL[nl]); nl++; }
  for(int k=0;k<nl;k++) mkvalid(&L[k],AL[k]);
  int *nx=NULL,*ny=NULL; int pw=0,ph=0;
  for(int k=nl-1;k>=0;k--){
    Lvl*l=&L[k]; int w=l->w,h=l->h; int n=w*h;
    int nv=0; for(int i=0;i<n;i++) if(l->valid[i]) nv++;
    int *vl=malloc((nv?nv:1)*sizeof(int)); nv=0; for(int i=0;i<n;i++) if(l->valid[i]) vl[nv++]=i;
    u8*tg=calloc(n,1); for(int y=0;y<h;y++)for(int x=0;x<w;x++) if(l->hole[y*w+x]) for(int dy=-R;dy<=R;dy++)for(int dx=-R;dx<=R;dx++){int X=x+dx,Y=y+dy; if(X>=0&&Y>=0&&X<w&&Y<h) tg[Y*w+X]=1;}
    int *mx=malloc(n*sizeof(int)),*my=malloc(n*sizeof(int)); float*md=malloc(n*sizeof(float));
    if(k==nl-1){ // onion-peel fill
      u8*known=malloc(n); for(int i=0;i<n;i++) known[i]=!l->hole[i]; int left=1;
      while(left){ left=0; u8*nk=malloc(n); memcpy(nk,known,n);
        for(int y=0;y<h;y++)for(int x=0;x<w;x++){ int i=y*w+x; if(known[i]) continue; float s[3]={0,0,0}; int c=0;
          for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++){int X=x+dx,Y=y+dy; if(X<0||Y<0||X>=w||Y>=h) continue; int j=Y*w+X; if(known[j]){ for(int q=0;q<3;q++) s[q]+=l->im[j*3+q]; c++; }}
          if(c){ for(int q=0;q<3;q++) l->im[i*3+q]=s[q]/c; nk[i]=1; } else left=1; }
        memcpy(known,nk,n); free(nk); }
      free(known);
    } else {
      Lvl*c=&L[k+1]; for(int y=0;y<h;y++)for(int x=0;x<w;x++){ int i=y*w+x; if(!l->hole[i]) continue;
        float fx=(x+.5f)/2-.5f, fy=(y+.5f)/2-.5f; int x0=(int)floorf(fx),y0=(int)floorf(fy); float ax=fx-x0,ay=fy-y0;
        for(int q=0;q<3;q++){ float v=0; for(int j=0;j<4;j++){ int X=x0+(j&1),Y=y0+(j>>1); if(X<0)X=0; if(Y<0)Y=0; if(X>=c->w)X=c->w-1; if(Y>=c->h)Y=c->h-1; float wt=((j&1)?ax:1-ax)*((j>>1)?ay:1-ay); v+=wt*c->im[(Y*c->w+X)*3+q]; } l->im[i*3+q]=v; } } }
    if(nv==0){ fprintf(stderr,"level %d no sources, skip\n",k); if(nx){free(nx);free(ny);nx=NULL;ny=NULL;} free(mx);free(my);free(md);free(tg);free(vl); continue; }
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){ int i=y*w+x; if(!tg[i]) continue; int qx=0,qy=0, ok=0;
      if(nx){ int cx=x/2,cy=y/2; if(cx<pw&&cy<ph&&nx[cy*pw+cx]>=0){ qx=nx[cy*pw+cx]*2+(x&1); qy=ny[cy*pw+cx]*2+(y&1); if(qx<w&&qy<h&&l->valid[qy*w+qx]) ok=1; } }
      if(!ok){ int v=vl[rnd()%nv]; qx=v%w; qy=v/w; }
      mx[i]=qx;my[i]=qy;md[i]=pdist(l,x,y,qx,qy,1e30f); }
    int EM = k==0?4:(k<3?6:10);
    float *acc=malloc((size_t)n*4*sizeof(float));
    for(int em=0;em<EM;em++){
      for(int it=0;it<5;it++){ int rev=it&1;
        for(int yy=0;yy<h;yy++){ int y=rev?h-1-yy:yy; for(int xx=0;xx<w;xx++){ int x=rev?w-1-xx:xx; int i=y*w+x; if(!tg[i]) continue;
          int bx=mx[i],by=my[i]; float bd=md[i]; int st=rev?1:-1;
          int nbs[2][2]={{x+st,y},{x,y+st}};
          for(int t=0;t<2;t++){ int X=nbs[t][0],Y=nbs[t][1]; if(X<0||Y<0||X>=w||Y>=h) continue; int j=Y*w+X; if(!tg[j]) continue;
            int qx=mx[j]-(X-x),qy=my[j]-(Y-y); if(qx<0||qy<0||qx>=w||qy>=h||!l->valid[qy*w+qx]) continue;
            float d=pdist(l,x,y,qx,qy,bd); if(d<bd){bd=d;bx=qx;by=qy;} }
          int rad=w>h?w:h; while(rad>=1){ int qx=bx+(int)(rnd()%(2*rad+1))-rad, qy=by+(int)(rnd()%(2*rad+1))-rad;
            if(qx>=0&&qy>=0&&qx<w&&qy<h&&l->valid[qy*w+qx]){ float d=pdist(l,x,y,qx,qy,bd); if(d<bd){bd=d;bx=qx;by=qy;} } rad/=2; }
          mx[i]=bx;my[i]=by;md[i]=bd; } } }
      memset(acc,0,(size_t)n*4*sizeof(float));
      float sig2; { int c=0; for(int i=0;i<n;i++) if(tg[i]) c++; float*tmp=malloc((c?c:1)*sizeof(float)); c=0; for(int i=0;i<n;i++) if(tg[i]) tmp[c++]=md[i];
        float med=1; if(c){ qsort(tmp,c,sizeof(float),cmpf); med=tmp[c/2]; } free(tmp); sig2=med*SHARP/(PS*PS); if(sig2<1) sig2=1; }
      for(int y=0;y<h;y++)for(int x=0;x<w;x++){ int i=y*w+x; if(!tg[i]) continue; float wt=expf(-md[i]/(PS*PS)/(2*sig2));
        for(int dy=-R;dy<=R;dy++){ int Y=y+dy; if(Y<0||Y>=h) continue; for(int dx=-R;dx<=R;dx++){ int X=x+dx; if(X<0||X>=w) continue; int j=Y*w+X; if(!l->hole[j]) continue;
          float*s=l->im+((size_t)(my[i]+dy)*w+mx[i]+dx)*3; acc[j*4]+=wt*s[0];acc[j*4+1]+=wt*s[1];acc[j*4+2]+=wt*s[2];acc[j*4+3]+=wt; } } }
      for(int j=0;j<n;j++) if(l->hole[j]&&acc[j*4+3]>0) for(int q=0;q<3;q++) l->im[j*3+q]=acc[j*4+q]/acc[j*4+3];
      for(int i=0;i<n;i++) if(tg[i]) md[i]=pdist(l,i%w,i/w,mx[i],my[i],1e30f);
    }
    free(acc);
    if(nx){free(nx);free(ny);} nx=malloc(n*sizeof(int)); ny=malloc(n*sizeof(int)); for(int i=0;i<n;i++){ nx[i]=tg[i]?mx[i]:-1; ny[i]=my[i]; } pw=w;ph=h;
    free(mx);free(my);free(md);free(tg);free(vl);
  }
  FILE*f=fopen(argv[6],"wb"); for(int i=0;i<N*3;i++){ float v=L[0].im[i]; fputc(v<0?0:v>255?255:(int)(v+.5f),f);} fclose(f);
  return 0; }
