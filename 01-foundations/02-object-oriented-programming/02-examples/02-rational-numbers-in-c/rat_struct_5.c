struct rat
{
	int num;
	int den;
};
struct rat reduce(struct rat c)
{
	int hcf,dividend=c.num,divisor=c.den,rem;
	while(dividend%divisor!=0)
	{
		rem=dividend%divisor;
		dividend=divisor;
		divisor=rem;
	}
	hcf=divisor;
	c.num=c.num/hcf;
	c.den=c.den/hcf;	
	
	return c;
}	
