#include <klu.h>
#include <stdio.h>

int main(void)
{
#if (KLU_VERSION >= KLU_VERSION_CODE (1,2))
    printf ("This is version 1.2 or later\n");
    return 0;
#else
    printf ("This version of suitesparse/klu is too old.\n");
    return 1;
#endif
}

