#include <bits/stdc++.h>
#include <GL/glut.h>
using namespace std;

struct Point { double x, y; };
vector<Point> polygon, clipped;
double xmin, ymin, xmax, ymax;

// Determines if a point is on the valid side of the clipping edge
bool inside(Point p, int edge) {
    if (edge == 0) return p.x >= xmin;
    if (edge == 1) return p.x <= xmax;
    if (edge == 2) return p.y >= ymin;
    return p.y <= ymax;
}

// Calculates the intersection point between a polygon edge and a clipping boundary
Point intersection(Point a, Point b, int edge) {
    if (edge < 2) {
        double x = (edge == 0 ? xmin : xmax);
        double t = (x - a.x) / (b.x - a.x);
        return {x, a.y + t * (b.y - a.y)};
    }
    double y = (edge == 2 ? ymin : ymax);
    double t = (y - a.y) / (b.y - a.y);
    return {a.x + t * (b.x - a.x), y};
}

// Clips the polygon against a single edge
vector<Point> clipEdge(vector<Point> input, int edge) {
    vector<Point> output;
    if (input.empty()) return output;

    Point s = input.back();
    for (Point e : input) {
        bool si = inside(s, edge), ei = inside(e, edge);

        if (si && ei) output.push_back(e);
        else if (si && !ei) output.push_back(intersection(s, e, edge));
        else if (!si && ei) {
            output.push_back(intersection(s, e, edge));
            output.push_back(e);
        }
        s = e;
    }
    return output;
}

void display() {
    glClear(GL_COLOR_BUFFER_BIT);

    // Draw clipping window (White)
    glColor3f(1, 1, 1);
    glLineWidth(2);
    glBegin(GL_LINE_LOOP);
        glVertex2d(xmin, ymin);
        glVertex2d(xmax, ymin);
        glVertex2d(xmax, ymax);
        glVertex2d(xmin, ymax);
    glEnd();

    // Draw original polygon (Orange)
    glColor3f(1, 0.5, 0);
    glLineWidth(2);
    glBegin(GL_LINE_LOOP);
    for (Point p : polygon) glVertex2d(p.x, p.y);
    glEnd();

    // Draw clipped polygon (Green)
    glColor3f(0, 1, 0);
    glLineWidth(4);
    if (!clipped.empty()) {
        int mode = clipped.size() == 1 ? GL_POINTS :
                   clipped.size() == 2 ? GL_LINES : GL_LINE_LOOP;
        if (clipped.size() == 1) glPointSize(7);
        glBegin(mode);
        for (Point p : clipped) glVertex2d(p.x, p.y);
        glEnd();

        glPointSize(6);
        glBegin(GL_POINTS);
        for (Point p : clipped) glVertex2d(p.x, p.y);
        glEnd();
    }
    glFlush();
}

int main(int argc, char **argv) {
    // Input clipping window coordinates
    cout << "Enter clipping window (xmin ymin xmax ymax): ";
    if (!(cin >> xmin >> ymin >> xmax >> ymax) || xmin >= xmax || ymin >= ymax) return 1;
    
    // Input original polygon vertices
    cout << "Enter number of polygon vertices: ";
    int n;
    if (!(cin >> n) || n < 3) return 1;
    
    polygon.resize(n);
    cout << "Enter the vertices (x y):\n";
    for (Point &p : polygon)
        if (!(cin >> p.x >> p.y)) return 1;

    // Apply Sutherland-Hodgman clipping for all 4 edges
    clipped = polygon;
    for (int edge = 0; edge < 4; edge++) {
        clipped = clipEdge(clipped, edge);
    }

    // Print resulting clipped vertices to the console
    cout << "\n--- Final Clipped Polygon Vertices ---\n";
    if (clipped.empty()) {
        cout << "Polygon completely clipped (no vertices remain).\n";
    } else {
        for (const Point& p : clipped) {
            cout << "(" << p.x << ", " << p.y << ")\n";
        }
    }

    // Dynamic camera and viewport sizing
    double left = xmin, right = xmax, bottom = ymin, top = ymax;
    for (Point p : polygon) {
        left = min(left, p.x); right = max(right, p.x);
        bottom = min(bottom, p.y); top = max(top, p.y);
    }
    double size = max(right - left, top - bottom) * 1.2;
    double mx = (left + right) / 2, my = (bottom + top) / 2;

    // OpenGL Initialization
    glutInit(&argc, argv);
    glutInitDisplayMode(GLUT_SINGLE | GLUT_RGB);
    glutInitWindowSize(700, 700);
    glutCreateWindow("Phase 3: Sutherland-Hodgman Polygon Clipping");
    glClearColor(0, 0, 0, 1);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    gluOrtho2D(mx - size / 2, mx + size / 2, my - size / 2, my + size / 2);
    glutDisplayFunc(display);
    glutMainLoop();
    
    return 0;
}