struct rat
{
	int num;
	int den;
};
struct rat  division(struct rat a,struct rat b)
{
	struct rat c;
	c.den=a.den*b.num;
	c.num=a.num*b.den;
	
	return c;
}
