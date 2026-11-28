/*
(a) Checks if a user keyed in integer is a Armstrong Number or Not
(b) Check if a user keyed in integer is an Adams Number or not.
(c) Generate a list of Armstrong numbers between user specified lower and upper limit
(d) Generate a list of Adams numbers between user specified lower and upper limit.
*/

#include "armstrong_number.h"
#include "oops_1_assignment_6cs23i1053_header_01.h"

int main()
{
	int n1, str1, end1, n2, str2, end2;
	cout << "Enter the integer to check if it is a Armstrong Number or Not" << endl;
	cin >> n1;

	bool k1 = checkArmstrong(n1);
	if (k1 == true)
		cout << "The given no is a Armstrong no " << endl;
	else
		cout << "The given no is not a Armstrong no " << endl;

	cout << "Enter the lower and upper limit to generate all Armstrong Number" << endl;
	cin >> str1 >> end1;
	if (str1 < end1)
		generateArmstrong(str1, end1);
	else
		cout << "Wrong range entered" << endl;

	cout << endl;
	cout << "Enter the integer to check if it is a Adams Number or Not" << endl;
	cin >> n2;

	bool k2 = checkAdams(n2);
	if (k2 == true)
		cout << "The given no is a Adams no " << endl;
	else
		cout << "The given no is not a Adams no " << endl;

	cout << "Enter the lower and upper limit to generate all Adams Number" << endl;
	cin >> str2 >> end2;

	if (str2 < end2)
		generateAdams(str2, end2);
	else
		cout << "Wrong range entered" << endl;
	return 0;
}
