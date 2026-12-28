#include "iris_gzip_strict.h"
#include <limits.h>
#include <stdlib.h>
#include <string.h>
#include <zlib.h>
iris_gz_status_t iris_gunzip_strict(const uint8_t *in, size_t in_len,
    uint8_t *out, size_t out_cap, size_t *out_len) {
    if (!out_len) return IRIS_GZ_ERR_ARGS;
    *out_len=0;
    if (!in || !in_len || (!out && out_cap)) return IRIS_GZ_ERR_ARGS;
    if (in_len>UINT_MAX || out_cap>=UINT_MAX) return IRIS_GZ_ERR_SIZE;
    /* A spare byte lets zlib verify the trailer even at exact output cap. */
    uint8_t *scratch=malloc(out_cap+1);
    if (!scratch) return IRIS_GZ_ERR_MEMORY;
    z_stream s={0};
    if (inflateInit2(&s,16+MAX_WBITS)!=Z_OK) {free(scratch);return IRIS_GZ_ERR_INIT;}
    s.next_in=(Bytef*)in;s.avail_in=(uInt)in_len;
    s.next_out=scratch;s.avail_out=(uInt)(out_cap+1);
    int rc=inflate(&s,Z_FINISH);
    size_t decoded=out_cap+1-s.avail_out;
    iris_gz_status_t result=IRIS_GZ_ERR_INFLATE;
    if(decoded>out_cap) result=IRIS_GZ_ERR_SIZE;
    else if(rc==Z_STREAM_END) {
        if(s.avail_in) result=IRIS_GZ_ERR_TRAILING;
        else {if(decoded)memcpy(out,scratch,decoded);*out_len=decoded;result=IRIS_GZ_OK;}
    } else if(rc==Z_BUF_ERROR) result=IRIS_GZ_ERR_EOF;
    inflateEnd(&s);free(scratch);
    return result;
}
