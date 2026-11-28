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

// 2D Shapes Base Class
class TwoDShape : public Shape
{
public:
    virtual float area() const = 0;                        // Only area for 2D shapes
    virtual float volume() const override { return 0.0f; } // Volume is not applicable for 2D shapes
};

// 3D Shapes Base Class
class ThreeDShape : public Shape
{
public:
    virtual float area() const = 0;               // Surface area for 3D shapes
    virtual float volume() const = 0;             // Volume for 3D shapes
    virtual float lateralSurfaceArea() const = 0; // Lateral Surface Area for 3D shapes
};

// 2D Shape Derivations
class Circle : public TwoDShape
{
protected:
    int radius;

public:
    Circle(int r = 0) : radius(r) {}
    void printShapeDetails() const override;
    void printShapeName() const override;
    float area() const override;
    float volume() const override { return 0.0f; } // No volume for a 2D circle
};

class Rectangle : public TwoDShape
{
protected:
    int length, width;

public:
    Rectangle(int l = 0, int w = 0) : length(l), width(w) {}
    void printShapeDetails() const override;
    void printShapeName() const override;
    float area() const override;
    float volume() const override { return 0.0f; }
};

class Triangle : public TwoDShape
{
protected:
    int base, height;

public:
    Triangle(int b = 0, int h = 0) : base(b), height(h) {}
    void printShapeDetails() const override;
    void printShapeName() const override;
    float area() const override;
    float volume() const override { return 0.0f; }
};

// 3D Shape Derivations
class Cylinder : public ThreeDShape
{
protected:
    int radius, height;

public:
    Cylinder(int r = 0, int h = 0) : radius(r), height(h) {}
    void printShapeDetails() const override;
    void printShapeName() const override;
    float area() const override;
    float volume() const override;
    float lateralSurfaceArea() const override;
};

class Sphere : public ThreeDShape
{
protected:
    int radius;

public:
    Sphere(int r = 0) : radius(r) {}
    void printShapeDetails() const override;
    void printShapeName() const override;
    float area() const override;
    float volume() const override;
    float lateralSurfaceArea() const override { return 0.0f; } // Sphere has no lateral surface area
};

class Cone : public ThreeDShape
{
protected:
    int radius, height;

public:
    Cone(int r = 0, int h = 0) : radius(r), height(h) {}
    void printShapeDetails() const override;
    void printShapeName() const override;
    float area() const override;
    float volume() const override;
    float lateralSurfaceArea() const override;
};
