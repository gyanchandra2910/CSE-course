#include <iostream>

class String
{
private:
	int n;
	char *str;

public:
	String();
	String(const char *p);
	String(const String &p);
	~String();

	// String operations
	void strcpy(const char *str1);
	String strev() const;
	int strcmp(const char *str1) const;
	String strsub(int a, int b) const;
	bool strCheckPalindrome() const;
	void strcat(const char *str1);
	void lpad(int width);
	void rpad(int width);

	// Operator overloading
	bool operator==(const String &str1) const;
	String operator+=(const String &str1);
	// String operator/() const;
	String operator++();
	String operator++(int);
	String operator--();
	String operator--(int);

	// For display purposes
	const char *getString() const;
};
