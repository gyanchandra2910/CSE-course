#include <stdio.h>

// Function prototypes
int factorial(int n);
int fibonacci(int n);
int sum(int n);
int sum_of_squares(int n);
int sum_of_cubes(int n);

int main(void) {
    int n;

    // User inputs the value of n
    printf("Enter a number: ");
    scanf("%d", &n);

    // Define individual function pointers
    int (*factPtr)(int) = factorial;
    int (*fibPtr)(int) = fibonacci;
    int (*sumPtr)(int) = sum;
    int (*sumSquaresPtr)(int) = sum_of_squares;
    int (*sumCubesPtr)(int) = sum_of_cubes;

    // Calculate and print results using each function pointer
    printf("Factorial of %d: %d\n", n, factPtr(n));
    printf("Fibonacci of %d: %d\n", n, fibPtr(n));
    printf("Sum from 1 to %d: %d\n", n, sumPtr(n));
    printf("Sum of squares from 1 to %d: %d\n", n, sumSquaresPtr(n));
    printf("Sum of cubes from 1 to %d: %d\n", n, sumCubesPtr(n));

    return 0;
}

// Function to calculate factorial of n
int factorial(int n) {
    if (n == 0 || n == 1) {
        return 1;
    }
    return n * factorial(n - 1);
}

// Function to calculate nth Fibonacci number
int fibonacci(int n) {
    if (n == 0) return 0;
    if (n == 1) return 1;
    return fibonacci(n - 1) + fibonacci(n - 2);
}

// Function to calculate sum from 1 to n
int sum(int n) {
    return (n * (n + 1)) / 2; // Sum of first n numbers
}

// Function to calculate sum of squares from 1 to n
int sum_of_squares(int n) {
    return (n * (n + 1) * (2 * n + 1)) / 6; // Sum of squares formula
}

// Function to calculate sum of cubes from 1 to n
int sum_of_cubes(int n) {
    int sum_n = (n * (n + 1)) / 2;
    return sum_n * sum_n; // Sum of cubes formula is (sum of first n numbers)^2
}