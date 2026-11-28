#include "string_class.h"
using namespace std;

int main()
{
	// Create String objects
	String s1("Hello");
	String s2("World");

	// Display original strings
	cout << "Original String 1: " << s1.getString() << endl;
	cout << "Original String 2: " << s2.getString() << endl;

	// String Concatenation using += operator
	s1 += s2; // Concatenate s2 to s1
	cout << "Concatenated String: " << s1.getString() << endl;

	// Palindrome Check
	String s3("madam");
	cout << "Is 'madam' a palindrome? " << (s3.strCheckPalindrome() ? "Yes" : "No") << endl;

	// Generate Substring
	String substring = s1.strsub(0, 4); // Get substring from index 0 to 4
	cout << "Substring (0 to 4): " << substring.getString() << endl;

	// Pre-increment example
	++s1; // Increment all characters in s1
	cout << "Incremented String 1: " << s1.getString() << endl;

	// Post-increment example
	String oldString = s2++; // Increment all characters in s2
	cout << "Old String 2 (before increment): " << oldString.getString() << endl;
	cout << "Incremented String 2: " << s2.getString() << endl;

	--s1; // Decrement all characters in s1
	cout << "Decremented String 1: " << s1.getString() << endl;

	// Post-decrement example
	String oldString2 = s2--; // Decrement all characters in s2
	cout << "Old String 2 (before decrement): " << oldString2.getString() << endl;
	cout << "Decremented String 2: " << s2.getString() << endl;

	return 0;
}
