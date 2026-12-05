#include <GL/freeglut.h>
#include <stdlib.h>
#include <iostream>

// Default Colors based on the image
float roofR = 0.93f, roofG = 0.33f, roofB = 0.38f; // Light Red for Roof
float wallR = 0.28f, wallG = 0.73f, wallB = 0.92f; // Light Blue for Wall

void init() {
    glClearColor(1.0, 1.0, 1.0, 1.0); // White background
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    gluOrtho2D(-1.0, 1.0, -1.0, 1.0); // Coordinate system from -1 to 1
}

void drawHouse() {
    // 1. Draw Main Wall (Blue Rectangle)
    glColor3f(wallR, wallG, wallB);
    glBegin(GL_QUADS);
        glVertex2f(-0.5f, -0.6f); // Bottom-left
        glVertex2f(0.5f, -0.6f);  // Bottom-right
        glVertex2f(0.5f, 0.1f);   // Top-right
        glVertex2f(-0.5f, 0.1f);  // Top-left
    glEnd();

    // Wall Outline (Black border as seen in image)
    glColor3f(0.1f, 0.1f, 0.1f);
    glLineWidth(3.0f);
    glBegin(GL_LINE_LOOP);
        glVertex2f(-0.5f, -0.6f);
        glVertex2f(0.5f, -0.6f);
        glVertex2f(0.5f, 0.1f);
        glVertex2f(-0.5f, 0.1f);
    glEnd();

    // 2. Draw Roof (Red Triangle)
    glColor3f(roofR, roofG, roofB);
    glBegin(GL_TRIANGLES);
        glVertex2f(-0.55f, 0.1f); // Bottom-left overhang
        glVertex2f(0.55f, 0.1f);  // Bottom-right overhang
        glVertex2f(0.0f, 0.7f);   // Top peak
    glEnd();

    // Roof Outline
    glColor3f(0.1f, 0.1f, 0.1f);
    glBegin(GL_LINE_LOOP);
        glVertex2f(-0.55f, 0.1f);
        glVertex2f(0.55f, 0.1f);
        glVertex2f(0.0f, 0.7f);
    glEnd();

    // 3. Draw Door (White Rectangle)
    glColor3f(1.0f, 1.0f, 1.0f);
    glBegin(GL_QUADS);
        glVertex2f(-0.1f, -0.6f);
        glVertex2f(0.1f, -0.6f);
        glVertex2f(0.1f, -0.2f);
        glVertex2f(-0.1f, -0.2f);
    glEnd();

    // Door Outline
    glColor3f(0.1f, 0.1f, 0.1f);
    glBegin(GL_LINE_LOOP);
        glVertex2f(-0.1f, -0.6f);
        glVertex2f(0.1f, -0.6f);
        glVertex2f(0.1f, -0.2f);
        glVertex2f(-0.1f, -0.2f);
    glEnd();

    // 4. Draw Left Window (White Square)
    glColor3f(1.0f, 1.0f, 1.0f);
    glBegin(GL_QUADS);
        glVertex2f(-0.35f, -0.35f);
        glVertex2f(-0.2f, -0.35f);
        glVertex2f(-0.2f, -0.2f);
        glVertex2f(-0.35f, -0.2f);
    glEnd();

    // Left Window Outline
    glColor3f(0.1f, 0.1f, 0.1f);
    glBegin(GL_LINE_LOOP);
        glVertex2f(-0.35f, -0.35f);
        glVertex2f(-0.2f, -0.35f);
        glVertex2f(-0.2f, -0.2f);
        glVertex2f(-0.35f, -0.2f);
    glEnd();

    // 5. Draw Right Window (White Square)
    glColor3f(1.0f, 1.0f, 1.0f);
    glBegin(GL_QUADS);
        glVertex2f(0.2f, -0.35f);
        glVertex2f(0.35f, -0.35f);
        glVertex2f(0.35f, -0.2f);
        glVertex2f(0.2f, -0.2f);
    glEnd();

    // Right Window Outline
    glColor3f(0.1f, 0.1f, 0.1f);
    glBegin(GL_LINE_LOOP);
        glVertex2f(0.2f, -0.35f);
        glVertex2f(0.35f, -0.35f);
        glVertex2f(0.35f, -0.2f);
        glVertex2f(0.2f, -0.2f);
    glEnd();
}

void display() {
    glClear(GL_COLOR_BUFFER_BIT);
    drawHouse();
    glFlush(); // Render now
}

// Keyboard Event: Change roof color based on key press
void keyboardEvent(unsigned char key, int x, int y) {
    if (key == 'r' || key == 'R') {
        roofR = 0.9f; roofG = 0.1f; roofB = 0.1f; // Dark Red
    } else if (key == 'g' || key == 'G') {
        roofR = 0.1f; roofG = 0.8f; roofB = 0.1f; // Green
    } else if (key == 'd' || key == 'D') {
        // Reset to default
        roofR = 0.93f; roofG = 0.33f; roofB = 0.38f;
        wallR = 0.28f; wallG = 0.73f; wallB = 0.92f;
    }
    glutPostRedisplay(); // Request screen update
}

// Mouse Event: Randomize wall color on Left Click
void mouseEvent(int button, int state, int x, int y) {
    if (button == GLUT_LEFT_BUTTON && state == GLUT_DOWN) {
        // Generate random colors between 0.0 and 1.0
        wallR = (float)rand() / RAND_MAX;
        wallG = (float)rand() / RAND_MAX;
        wallB = (float)rand() / RAND_MAX;
        glutPostRedisplay(); // Request screen update
    }
}

int main(int argc, char** argv) {
    std::cout << "--- OpenGL House Instructions ---" << std::endl;
    std::cout << "1. Left Mouse Click: Changes Wall color randomly." << std::endl;
    std::cout << "2. Press 'R' key: Changes Roof to Dark Red." << std::endl;
    std::cout << "3. Press 'G' key: Changes Roof to Green." << std::endl;
    std::cout << "4. Press 'D' key: Reset to Default colors." << std::endl;

    glutInit(&argc, argv);
    glutInitDisplayMode(GLUT_SINGLE | GLUT_RGB);
    glutInitWindowSize(600, 600);
    glutInitWindowPosition(100, 100);
    glutCreateWindow("Lab Exercise 1 - Interactive House");
    
    init();
    
    // Register callback functions
    glutDisplayFunc(display);
    glutKeyboardFunc(keyboardEvent);
    glutMouseFunc(mouseEvent);
    
    glutMainLoop();
    return 0;
}