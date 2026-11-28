#include "string_class.h"

String::String()
{
	n = 0;
	str = nullptr;
}

String::String(const char *p)
{
	n = 0;
	while (p[n] != '\0')
		n++;
	str = new char[n + 1];
	strcpy(p);
}

// Copy constructor
String::String(const String &p)
{
	n = p.n;
	str = new char[n + 1];
	strcpy(p.str);
}

// Destructor
String::~String()
{
	delete[] str;
}

int size(char *s)
{
	int i = 0, count = 0;
	while (s[i] != '\0')
	{
		i++;
		count++;
	}
	return count;
}

void String::strcpy(const char *str1)
{
	delete[] str; // Prevent memory leak
	n = 0;
	while (str1[n] != '\0')
		n++;
	str = new char[n + 1];
	for (int i = 0; i < n; ++i)
	{
		str[i] = str1[i];
	}
	str[n] = '\0';
}

String String::strev() const
{
	String temp;
	temp.n = n;
	temp.str = new char[n + 1];
	for (int i = 0; i < n; ++i)
	{
		temp.str[i] = str[n - 1 - i];
	}
	temp.str[n] = '\0';
	return temp;
}

int String::strcmp(const char *str1) const
{
	int i = 0;
	while (i < n && str[i] == str1[i])
	{
		i++;
	}
	return (i == n) ? (str1[i] == '\0' ? 0 : -1) : (str[i] < str1[i] ? -1 : 1);
}

// int String::strcmp(char *str1)
// {
// 	int n1 = size(str1);
// 	int i = 0, j = 0;
// 	int checkEqual = 0;
// 	while (i <= n && j <= n1)
// 	{
// 		if (str[i] < str1[i])
// 			return -1;
// 		else if (str[i] > str1[i])
// 			return 1;
// 		if (str[i] == str1[i])
// 			checkEqual = 1;
// 	}
// 	if (checkEqual == 1)
// 		return 0;
// }

String String::strsub(int a, int b) const
{
	if (a < 0 || b >= n || a > b)
		return String();
	String temp;
	temp.n = b - a + 1;
	temp.str = new char[temp.n + 1];
	for (int i = 0; i < temp.n; ++i)
	{
		temp.str[i] = str[a + i];
	}
	temp.str[temp.n] = '\0';
	return temp;
}

bool String::strCheckPalindrome() const
{
	return (*this == strev());
}

// bool String::strCheckPalindrome()
// {
// 	String str1(str);
// 	String str2(str1.strev());

// 	int c = strcmp(str2);
// 	if (c == 0)
// 		return true;
// 	else
// 		return false;
// }

void String::strcat(const char *str1)
{
	int len1 = n;
	int len2 = 0;
	while (str1[len2] != '\0')
		len2++;
	char *newStr = new char[len1 + len2 + 1];
	for (int i = 0; i < len1; i++)
	{
		newStr[i] = str[i];
	}
	for (int i = 0; i < len2; i++)
	{
		newStr[len1 + i] = str1[i];
	}
	newStr[len1 + len2] = '\0';
	delete[] str;
	str = newStr;
	n += len2;
}

// void String::strcat(char *str1);
// {
// 	char temp[n];
// 	for (int i = 0; i < n; i++)
// 		temp[i] = str[i];
// 	int n1 = n;
// 	n = n + size(str1);

// 	delete[] str;
// 	str = new char[n];

// 	int i;
// 	for (i = 0; i < n1; i++)
// 	{
// 		str[i] = temp[i];
// 	}
// 	for (; i <= n; i++)
// 	{
// 		str[i] = str1[i];
// 	}
// }

bool String::operator==(const String &str1) const
{
	return n == str1.n && strcmp(str1.str) == 0;
}

// bool String::operator==(const String &str1)
// {
// 	if (n != str1.n)
// 		return false;

// 	for (int i = 0; i < n; i++)
// 	{
// 		if (str[i] != str1.str[i])
// 			return false;
// 	}
// 	return true;
// }

String String::operator+=(const String &str1)
{
	strcat(str1.str);
	return *this; // Return current object
}

// String String::operator+=(const String &str1)
// {
// 	String temp;
// 	temp.n = n + str1.n;
// 	temp.str = new char[temp.n];
// 	int i;
// 	for (i = 0; i < n; i++)
// 	{
// 		temp.str[i] = str[i];
// 	}
// 	for (; i < temp.n; i++)
// 	{
// 		temp.str[i] = str1.str[i];
// 	}
// 	return temp;
// }

// void String::operator/()
// {
// 	strev();
// }

// String String::operator/() const
// {
// 	return strev();
// }

// Pre-increment
String String::operator++()
{
	for (int i = 0; i < n; ++i)
	{
		++str[i];
	}
	return *this; // Return current object
}

// Post-increment
String String::operator++(int)
{
	String temp = *this; // Store current state
	for (int i = 0; i < n; ++i)
	{
		++str[i];
	}
	return temp; // Return old state
}

// void String::operator++()
// {
// 	for (int i = 0; i < n; i++)
// 	{
// 		++str[i];
// 	}
// }

// void String::operator++(char)
// {
// 	for (int i = 0; i < n; i++)
// 	{
// 		str[i]++;
// 	}
// }

String String::operator--()
{
	for (int i = 0; i < n; i++)
	{
		--str[i];
	}
	return *this;
}

String String::operator--(int)
{
	String temp = *this;
	for (int i = 0; i < n; i++)
	{
		str[i]--;
	}
	return temp;
}

const char *String::getString() const
{
	return str; 
}
