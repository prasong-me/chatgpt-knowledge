/* Single-member gzip research profile; stdin -> stdout only after validated EOF.
 * Build: cc -std=c11 -O2 -Wall -Wextra gzip_strict.c -lz -o gzip_strict
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <zlib.h>
#define LIMIT (1024u*1024u)
int main(void) {
  z_stream s; memset(&s,0,sizeof(s));
  if(inflateInit2(&s,16+MAX_WBITS)!=Z_OK) return 2;
  unsigned char in[4096],out[4096];
  unsigned char *all=malloc(LIMIT?LIMIT:1); size_t total=0; int status=1;
  if(!all) {inflateEnd(&s);return 2;}
  for (;;) {
    if(s.avail_in==0) {
      size_t n=fread(in,1,sizeof(in),stdin);
      if(!n) {fprintf(stderr,"unexpected EOF\n");break;}
      s.next_in=in;s.avail_in=(uInt)n;
    }
    s.next_out=out;s.avail_out=sizeof(out);
    int rc=inflate(&s,Z_NO_FLUSH);
    size_t n=sizeof(out)-s.avail_out;
    if(n>LIMIT-total) {fprintf(stderr,"decoded size limit\n");break;}
    memcpy(all+total,out,n);total+=n;
    if(rc==Z_STREAM_END) {
      if(s.avail_in || fgetc(stdin)!=EOF || ferror(stdin)) {fprintf(stderr,"trailing bytes or input error\n");break;}
      if(fwrite(all,1,total,stdout)!=total || fflush(stdout)!=0) {fprintf(stderr,"output error\n");break;}
      status=0;break;
    }
    if(rc!=Z_OK) {fprintf(stderr,"invalid gzip or trailer: %d\n",rc);break;}
  }
  free(all);inflateEnd(&s);return status;
}
