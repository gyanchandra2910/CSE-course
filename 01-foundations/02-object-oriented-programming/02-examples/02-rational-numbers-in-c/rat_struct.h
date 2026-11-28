#include<stdio.h>
struct rat
{
	int num;
	int den;
};
struct rat  add(struct rat a,struct rat b);
struct rat  subtract(struct rat a,struct rat b);
struct rat  product(struct rat a,struct rat b);
struct rat  division(struct rat a,struct rat b);

struct rat  construct(int numo,int deno);	
struct rat  reduce(struct rat a);
