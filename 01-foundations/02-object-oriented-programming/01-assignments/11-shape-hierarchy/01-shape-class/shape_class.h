#include <iostream>
#include <cmath>
constexpr double PI = 3.14159;

class Shape
{
public:
    virtual void printShapeDetails() const = 0;
    virtual void printShapeName() const = 0;
    virtual float area() const = 0;
    virtual float volume() const = 0;
    virtual ~Shape() {}
};

class Point : public Shape
{
protected:
    int x, y;

public:
    Point(int a = 0, int b = 0) : x(a), y(b) {}
    void printShapeDetails() const override;
    void printShapeName() const override;
    float area() const override { return 0.0f; }
    float volume() const override { return 0.0f; }
};

class Circle : public Point
{
protected:
    int radius;

public:
    Circle(int a = 0, int b = 0, int r = 0) : Point(a, b), radius(r) {}
    void printShapeDetails() const override;
    void printShapeName() const override;
    float area() const override;
    float volume() const override { return 0.0f; } // No volume for a 2D circle
};

class Cylinder : public Circle
{
protected:
    int height;

public:
    Cylinder(int a = 0, int b = 0, int r = 0, int h = 0) : Circle(a, b, r), height(h) {}
    void printShapeDetails() const override;
    void printShapeName() const override;
    float area() const override;
    float volume() const override;
};
