#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#define N 9000
#define G 1600
static int g[G][G];static double X[N],Y[N];static int P[N];
double r(){return rand()/(RAND_MAX+1.0);}
int main(int c,char**v){srand(atoi(v[1]));for(int i=0;i<G;i++)for(int j=0;j<G;j++)g[i][j]=-1;
#define C(a) ((int)((a)+G/2))
g[G/2][G/2]=0;P[0]=-1;double R=1;
for(int n=1;n<N;n++){double t=r()*6.2831853,b=R+4,x=b*cos(t),y=b*sin(t);
 for(;;){double d=hypot(x,y);if(d>2.5*b+40){t=r()*6.2831853;x=b*cos(t);y=b*sin(t);continue;}
  double s=1;if(d>R+6)s=d-R-3;t=r()*6.2831853;x+=s*cos(t);y+=s*sin(t);
  if(d>R+3)continue; int cx=C(x),cy=C(y),h=-1;double bd=1.0;for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){int k=g[cy+i][cx+j];if(k>=0){double e=hypot(x-X[k],y-Y[k]);if(e<bd){bd=e;h=k;}}}
  if(h>=0){double e=bd>1e-6?bd:1e-6;x=X[h]+(x-X[h])/e;y=Y[h]+(y-Y[h])/e;X[n]=x;Y[n]=y;P[n]=h;
   if(g[C(y)][C(x)]<0)g[C(y)][C(x)]=n;d=hypot(x,y);if(d>R)R=d;break;}}}
for(int i=0;i<N;i++)printf("%f %f %d\n",X[i],Y[i],P[i]);}
