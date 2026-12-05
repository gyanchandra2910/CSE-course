#define GLUT_STATIC
#include <GL/glut.h>
#include <cmath>
#include <iostream>

using namespace std;

// =============================================================
// 1. MIDPOINT CIRCLE DRAWING ALGORITHM
// =============================================================

// Hollow Circle using Midpoint Algorithm
void drawCircleMidpoint(int xc, int yc, int r) {
    int x = 0;
    int y = r;
    int p = 1 - r; // Initial decision parameter

    auto plot8Points = [](int xc, int yc, int x, int y) {
        glBegin(GL_POINTS);
        glVertex2i(xc + x, yc + y);
        glVertex2i(xc - x, yc + y);
        glVertex2i(xc + x, yc - y);
        glVertex2i(xc - x, yc - y);
        glVertex2i(xc + y, yc + x);
        glVertex2i(xc - y, yc + x);
        glVertex2i(xc + y, yc - x);
        glVertex2i(xc - y, yc - x);
        glEnd();
    };

    plot8Points(xc, yc, x, y);

    while (x < y) {
        x++;
        if (p < 0) {
            p += 2 * x + 1;
        } else {
            y--;
            p += 2 * (x - y) + 1;
        }
        plot8Points(xc, yc, x, y);
    }
}

// Solid/Filled Circle using Midpoint Algorithm (Scanline Fill between symmetric octants)
void drawFilledCircleMidpoint(int xc, int yc, int r) {
    int x = 0;
    int y = r;
    int p = 1 - r;

    auto drawScanlines = [](int xc, int yc, int x, int y) {
        glBegin(GL_LINES);
        glVertex2i(xc - x, yc + y); glVertex2i(xc + x, yc + y);
        glVertex2i(xc - x, yc - y); glVertex2i(xc + x, yc - y);
        glVertex2i(xc - y, yc + x); glVertex2i(xc + y, yc + x);
        glVertex2i(xc - y, yc - x); glVertex2i(xc + y, yc - x);
        glEnd();
    };

    while (x <= y) {
        drawScanlines(xc, yc, x, y);
        x++;
        if (p < 0) {
            p += 2 * x + 1;
        } else {
            y--;
            p += 2 * (x - y) + 1;
        }
    }
}

// Upper Semi-Circle using Midpoint Algorithm (For Car Roof)
void drawUpperSemiCircleFilled(int xc, int yc, int r) {
    int x = 0;
    int y = r;
    int p = 1 - r;

    while (x <= y) {
        glBegin(GL_LINES);
        // Only plot upper half lines (y >= 0)
        glVertex2i(xc - x, yc + y); glVertex2i(xc + x, yc + y);
        glVertex2i(xc - y, yc + x); glVertex2i(xc + y, yc + x);
        glEnd();

        x++;
        if (p < 0) {
            p += 2 * x + 1;
        } else {
            y--;
            p += 2 * (x - y) + 1;
        }
    }
}

// =============================================================
// 2. SCENE COMPONENTS DRAWING
// =============================================================

void drawRoadAndZebra() {
    // Road Base (Brown Region)
    glColor3f(0.55f, 0.45f, 0.35f);
    glBegin(GL_QUADS);
        glVertex2i(180, 0);
        glVertex2i(800, 0);
        glVertex2i(800, 160);
        glVertex2i(180, 160);
    glEnd();

    // White Divider Border Lines
    glColor3f(1.0f, 1.0f, 1.0f);
    glLineWidth(8.0f);
    glBegin(GL_LINES);
        glVertex2i(175, 0);  glVertex2i(175, 175);
        glVertex2i(175, 160); glVertex2i(800, 160);
    glEnd();

    // Zebra Crossing Stripes (Left side)
    glColor3f(0.7f, 0.6f, 0.5f);
    for (int y = 10; y < 160; y += 35) {
        glBegin(GL_QUADS);
            glVertex2i(0, y);
            glVertex2i(150, y);
            glVertex2i(150, y + 18);
            glVertex2i(0, y + 18);
        glEnd();
    }
}

void drawTrafficLight() {
    // Pole (Grey)
    glColor3f(0.65f, 0.65f, 0.65f);
    glBegin(GL_QUADS);
        glVertex2i(70, 0);
        glVertex2i(90, 0);
        glVertex2i(90, 480);
        glVertex2i(70, 480);
    glEnd();

    // Horizontal Arm
    glBegin(GL_QUADS);
        glVertex2i(70, 450);
        glVertex2i(110, 450);
        glVertex2i(110, 480);
        glVertex2i(70, 480);
    glEnd();

    // Main Box Base (Grey Box)
    glBegin(GL_QUADS);
        glVertex2i(110, 420);
        glVertex2i(320, 420);
        glVertex2i(320, 500);
        glVertex2i(110, 500);
    glEnd();

    // Box Outline (Darker Grey)
    glColor3f(0.4f, 0.4f, 0.4f);
    glLineWidth(3.0f);
    glBegin(GL_LINE_LOOP);
        glVertex2i(110, 420);
        glVertex2i(320, 420);
        glVertex2i(320, 500);
        glVertex2i(110, 500);
    glEnd();

    // 1. Green Light (Midpoint Circle)
    glColor3f(0.0f, 0.65f, 0.58f);
    drawFilledCircleMidpoint(145, 460, 24);

    // 2. Yellow Light (Midpoint Circle)
    glColor3f(0.98f, 0.75f, 0.15f);
    drawFilledCircleMidpoint(215, 460, 24);

    // 3. Red Light (Midpoint Circle)
    glColor3f(0.88f, 0.1f, 0.1f);
    drawFilledCircleMidpoint(285, 460, 24);
}

void drawCar() {
    // A. Upper Curved Roof (Red Dome using Midpoint Semi-Circle)
    glColor3f(0.88f, 0.05f, 0.05f);
    drawUpperSemiCircleFilled(480, 220, 110);

    // B. Car Windows (Cyan Blocks inside roof)
    glColor3f(0.0f, 0.7f, 0.85f);
    // Left Window
    glBegin(GL_QUADS);
        glVertex2i(400, 225);
        glVertex2i(470, 225);
        glVertex2i(470, 290);
        glVertex2i(420, 290);
    glEnd();
    // Right Window
    glBegin(GL_QUADS);
        glVertex2i(485, 225);
        glVertex2i(555, 225);
        glVertex2i(540, 290);
        glVertex2i(485, 290);
    glEnd();

    // Window Borders (White Grid Lines)
    glColor3f(1.0f, 1.0f, 1.0f);
    glLineWidth(4.0f);
    glBegin(GL_LINE_LOOP);
        glVertex2i(400, 225); glVertex2i(470, 225);
        glVertex2i(470, 290); glVertex2i(420, 290);
    glEnd();
    glBegin(GL_LINE_LOOP);
        glVertex2i(485, 225); glVertex2i(555, 225);
        glVertex2i(540, 290); glVertex2i(485, 290);
    glEnd();

    // C. Car Lower Body (Main Red Hull)
    glColor3f(0.88f, 0.05f, 0.05f);
    glBegin(GL_QUADS);
        glVertex2i(320, 160);
        glVertex2i(640, 160);
        glVertex2i(640, 225);
        glVertex2i(320, 225);
    glEnd();

    // Curved front bumper
    drawUpperSemiCircleFilled(340, 180, 30);
    drawUpperSemiCircleFilled(620, 180, 30);

    // D. Headlights / Lights (Yellow & White Detail)
    glColor3f(1.0f, 0.9f, 0.2f);
    drawFilledCircleMidpoint(330, 190, 10);
    glColor3f(1.0f, 0.8f, 0.0f);
    drawFilledCircleMidpoint(635, 190, 6);

    // E. Wheels (Using Midpoint Circle Algorithm)
    // Left Wheel
    glColor3f(0.35f, 0.35f, 0.35f); // Outer Tyre
    drawFilledCircleMidpoint(390, 140, 32);
    glColor3f(0.8f, 0.8f, 0.8f);   // Inner Rim
    drawFilledCircleMidpoint(390, 140, 18);
    glColor3f(0.2f, 0.2f, 0.2f);   // Center Hub
    drawCircleMidpoint(390, 140, 10);

    // Right Wheel
    glColor3f(0.35f, 0.35f, 0.35f); // Outer Tyre
    drawFilledCircleMidpoint(570, 140, 32);
    glColor3f(0.8f, 0.8f, 0.8f);   // Inner Rim
    drawFilledCircleMidpoint(570, 140, 18);
    glColor3f(0.2f, 0.2f, 0.2f);   // Center Hub
    drawCircleMidpoint(570, 140, 10);
}

// =============================================================
// 3. MAIN DISPLAY & SETUP
// =============================================================

void display() {
    glClear(GL_COLOR_BUFFER_BIT);

    drawRoadAndZebra();
    drawTrafficLight();
    drawCar();

    glFlush();
}

void init() {
    glClearColor(1.0f, 1.0f, 1.0f, 1.0f); // White Background
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    gluOrtho2D(0, 800, 0, 600); // Screen Resolution: 800x600 pixels
}

int main(int argc, char** argv) {
    glutInit(&argc, argv);
    glutInitDisplayMode(GLUT_SINGLE | GLUT_RGB);
    glutInitWindowSize(800, 600);
    glutInitWindowPosition(100, 100);
    glutCreateWindow("Lab Exercise - Street Scene with Midpoint Circle");

    init();
    glutDisplayFunc(display);
    glutMainLoop();
    return 0;
}