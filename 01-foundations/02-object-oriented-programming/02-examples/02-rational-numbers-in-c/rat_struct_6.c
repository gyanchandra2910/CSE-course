struct rat
{
	int num;
	int den;
};
struct rat  subtract(struct rat a,struct rat b)
{
	struct rat c;
	c.den=a.den*b.den;
	c.num=a.num*b.den-b.num*a.den;
	
	return c;
}
