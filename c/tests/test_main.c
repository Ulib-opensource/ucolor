#include "ucolor.h"
#include <dirent.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define EXPECTED_JAVA_CASES 148u

typedef struct { const char *name; size_t id; } TestCase;
static const TestCase test_cases[] = {
#include "java_cases.inc"
};

bool run_java_case(size_t id);

static int find_case(const char *name) {
    for (size_t i=0;i<sizeof test_cases/sizeof test_cases[0];i++)
        if(strcmp(test_cases[i].name,name)==0)return (int)i;
    return -1;
}

static int inventory_check(void) {
    const char *directory="../src/test/java/ucolor";
    DIR *dir=opendir(directory);
    if(!dir){fprintf(stderr,"cannot open Java test inventory at %s\n",directory);return 1;}
    bool seen[EXPECTED_JAVA_CASES]={false};
    size_t count=0;
    struct dirent *entry;
    while((entry=readdir(dir))!=NULL){
        size_t len=strlen(entry->d_name);
        if(len<6||strcmp(entry->d_name+len-5,".java")!=0)continue;
        char path[512];snprintf(path,sizeof path,"%s/%s",directory,entry->d_name);
        FILE *file=fopen(path,"r");if(!file){closedir(dir);return 1;}
        char classname[256];memcpy(classname,entry->d_name,len-5);classname[len-5]=0;
        char line[2048];bool pending=false;
        while(fgets(line,sizeof line,file)){
            if(strstr(line,"@Test"))pending=true;
            if(!pending)continue;
            char *void_word=strstr(line,"void");if(!void_word)continue;
            char *p=void_word+4;while(*p==' '||*p=='\t')p++;
            char method[256];size_t m=0;while((*p=='_'||(*p>='a'&&*p<='z')||(*p>='A'&&*p<='Z')||(*p>='0'&&*p<='9'))&&m+1<sizeof method)method[m++]=*p++;
            if(!m) continue;
            method[m]=0;
            char full[600];snprintf(full,sizeof full,"%s.%s",classname,method);
            int idx=find_case(full);if(idx<0){fprintf(stderr,"Java test missing from C map: %s\n",full);fclose(file);closedir(dir);return 1;}
            if(seen[idx]){fprintf(stderr,"duplicate Java test: %s\n",full);fclose(file);closedir(dir);return 1;}
            seen[idx]=true;count++;pending=false;
        }
        fclose(file);
    }
    closedir(dir);
    if(count!=EXPECTED_JAVA_CASES){fprintf(stderr,"found %zu Java @Test methods, expected %u\n",count,EXPECTED_JAVA_CASES);return 1;}
    for(size_t i=0;i<EXPECTED_JAVA_CASES;i++)if(!seen[i]){fprintf(stderr,"C case not found in Java sources: %s\n",test_cases[i].name);return 1;}
    printf("PASS Java inventory: %u/%u methods mapped\n",EXPECTED_JAVA_CASES,EXPECTED_JAVA_CASES);
    return 0;
}

int main(void){
    const size_t count=sizeof test_cases/sizeof test_cases[0];
    if(count!=EXPECTED_JAVA_CASES){fprintf(stderr,"C parity table has %zu entries, expected %u\n",count,EXPECTED_JAVA_CASES);return 1;}
    for(size_t i=0;i<count;i++){
        ucolor_force_mode(UCOLOR_MODE_TRUE_COLOR);
        ucolor_reset_terminal_palette();
        if(!run_java_case(test_cases[i].id)){
            fprintf(stderr,"FAIL [%zu] %s\n",i,test_cases[i].name);
            return 1;
        }
    }
    printf("PASS %zu translated Java cases\n",count);
    return inventory_check();
}
