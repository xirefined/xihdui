/* xihdui - the crash recorder (crashrec.c): what xihdui did just before the game crashed, written when it does */
#ifndef CRASHREC_H
#define CRASHREC_H
#include <stdint.h>
#include <stddef.h>
#include <windows.h>

enum { CR_SETTEX = 1, CR_BIND, CR_RELEASE, CR_BEGINSB, CR_ENDSB, CR_CAPTURESB, CR_CREATESB, CR_APPLYSB, CR_SETRT, CR_PRESENT,
       CR_RESET, CR_DELETESB, CR_HOLD };
typedef void (*cr_state_fn)(char *out, size_t n);    /* a line on xihdui's own textures, for the report */
void cr_note(int kind, const void *a, uint32_t b, uint32_t c);
void cr_install(const char *dir, cr_state_fn state);  /* (dir: the addon's folder; crashes\ is made in it) */
void cr_uninstall(void);
int cr_write(EXCEPTION_POINTERS *ep, const char *why);   /* (also for a test: ep NULL) */
#endif
