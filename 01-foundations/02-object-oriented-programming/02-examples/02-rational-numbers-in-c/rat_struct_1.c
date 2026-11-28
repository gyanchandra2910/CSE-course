struct rat
{
	int num;
	int den;
};
struct rat  product(struct rat a,struct rat b)
{
	struct rat c;
	c.den=a.den*b.den;
	c.num=a.num*b.num;
	
	return c;
}
