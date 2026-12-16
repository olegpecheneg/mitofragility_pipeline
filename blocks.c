/* DNA Mathews 2004, ViennaRNA 2.8.0, 50-base arms, three unpaired N.
   x and y are in alignment order (y reversed). All costs in 0.01 kcal/mol.
   The hook signatures match vrna_E_exterior_stem and vrna_E_internal. */
typedef int (*stem_fn)(unsigned,int,int,void*);
typedef int (*loop_fn)(unsigned,unsigned,unsigned,unsigned,int,int,int,int,void*);
enum { N=50, INF=100000000 };
static int type(int x,int y) {
    static const int t[5][5]={{0},{0,0,0,0,5},{0,0,0,1,0},{0,0,2,0,3},{0,6,0,4,0}};
    return t[x][y];
}
typedef struct { int u,v,cost,t,x,y; } Edge;
typedef struct { int isolated, padded, count; Edge edge[325]; } Block;
static int min(int a,int b){return a<b?a:b;}

/* II scans from the outer end toward NNN, DD from the other outer end
   toward NNN. Store only reachable endpoints close enough to bridge. */
void build(const unsigned char *x,const unsigned char *y,int dd,void *p,
           int init,stem_fn stem,loop_fn loop,Block *out) {
    int cost[N][N];
    out->isolated=out->padded=INF;
    out->count=0;
    for(int i=0;i<N;i++)for(int j=0;j<N;j++){
        cost[i][j]=INF;
        int t=type(x[i],y[j]),r=type(y[j],x[i]);
        if(!t)continue;
        int a=i?x[i-1]:-1,b=j?y[j-1]:-1;
        int best=dd?stem(r,b,a,p):init+stem(t,a,b,p);
        for(int k=i-1;k>=0 && i-k<=31;k--){
            for(int l=j-1;l>=0 && i-k+j-l<=32;l--){
                int prev=cost[k][l];
                if(prev==INF)continue;
                int e=dd?loop(i-k-1,j-l-1,t,type(y[l],x[k]),x[i-1],y[j-1],x[k+1],y[l+1],p)
                        :loop(i-k-1,j-l-1,type(x[k],y[l]),r,x[k+1],y[l+1],x[i-1],y[j-1],p);
                best=min(best,prev+e);
            }
        }
        cost[i][j]=best;
        int u=N-1-i,v=N-1-j;
        a=u?x[i+1]:-1; b=v?y[j+1]:-1;
        int terminal=dd?init+stem(t,a,b,p):stem(r,b,a,p);
        out->isolated=min(out->isolated,best+terminal);
        if(!u)a=0;
        if(!v)b=0;
        terminal=dd?init+stem(t,a,b,p):stem(r,b,a,p);
        out->padded=min(out->padded,best+terminal);
        if(u+v<=24)out->edge[out->count++]=(Edge){u,v,best,dd?r:t,a,b};
    }
}

/* Any two-block path crosses the spacer exactly once. Six unpaired
   spacer positions leave 24 of the 30 unpaired positions in MAXLOOP. */
int bridge(const Block *ii,const Block *dd,void *p,loop_fn loop){
    int best=INF;
    for(int i=0;i<ii->count;i++){
        const Edge *a=&ii->edge[i];
        for(int j=0;j<dd->count;j++){
            const Edge *b=&dd->edge[j];
            int x=a->u+b->u+3,y=a->v+b->v+3;
            if(x+y<=30)best=min(best,a->cost+b->cost+
                loop(x,y,a->t,b->t,a->x,a->y,b->x,b->y,p));
        }
    }
    return best;
}
