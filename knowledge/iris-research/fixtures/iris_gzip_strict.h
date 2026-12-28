#ifndef IRIS_GZIP_STRICT_H
#define IRIS_GZIP_STRICT_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef enum { IRIS_GZ_OK=0, IRIS_GZ_ERR_ARGS, IRIS_GZ_ERR_INIT, IRIS_GZ_ERR_EOF,
 IRIS_GZ_ERR_SIZE, IRIS_GZ_ERR_TRAILING, IRIS_GZ_ERR_INFLATE, IRIS_GZ_ERR_MEMORY } iris_gz_status_t;
/* Single-member memory decode. Caller provides non-overlapping buffers.
 * On error out_len=0 and caller output bytes are unchanged. Scratch cap+1.
 */
iris_gz_status_t iris_gunzip_strict(const uint8_t *in, size_t in_len,
    uint8_t *out, size_t out_cap, size_t *out_len);
#ifdef __cplusplus
}
#endif
#endif
