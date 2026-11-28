struct rat
{
	int num;
	int den;
};
struct rat construct(int a,int b)
{
	struct rat con;
	con.num=a;
	con.den=b;
	
	return con;
}	
