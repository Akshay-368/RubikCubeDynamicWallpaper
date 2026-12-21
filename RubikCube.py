#This file is for creating and manipulating a Rubik's Cube to slove the scrambled state to solved state with the help of beginer's method.
import numpy as np
# First I will define the data structure for the Rubik's Cube
# I will use a multi-dimensional array to represent the cube
# Since each cube has 6 faces and each face has 3x3 stickers, I will use a 6x3x3 array
# Thus there will be 6 rows, each containing a 3x3 matrix
# Each face will be represented by a different color and different letter for representation of the top , bottom, left, right, front and back faces

cube = np.array([
    [ [ 'W1', 'W2', 'W3'], [ 'W4', 'W5', 'W6'], [ 'W7', 'W8', 'W9']],  # Top face (White) , first element of the array is the top face and inside it is a 3x3 matrix'
    [ [ 'R1', 'R2', 'R3'], [ 'R4', 'R5', 'R6'], [ 'R7', 'R8', 'R9']],  # Left face (Red)
    [ [ 'G1', 'G2', 'G3'], [ 'G4', 'G5', 'G6'], [ 'G7', 'G8', 'G9']],  # Front face (Green)
    [ [ 'O1', 'O2', 'O3'], [ 'O4', 'O5', 'O6'], [ 'O7', 'O8', 'O9']],  # Right face (Orange)
    [ [ 'B1', 'B2', 'B3'], [ 'B4', 'B5', 'B6'], [ 'B7', 'B8', 'B9']],  # Back face (Blue)
    [ [('Y1'), ('Y2'), ('Y3')], [('Y4'), ('Y5'), ('Y6')], [('Y7'), ('Y8'), ('Y9')]]  # Bottom face (Yellow)
])
# Inside the 3x3 matrix, each element represents a cell on the face of the cube ,
#  with the first element inside each face representing the top-most row of that face

top_face = cube[0]
left_face = cube[1]
front_face = cube[2]
right_face = cube[3]
back_face = cube[4]
bottom_face = cube[5]
faces = {
    'top': top_face,
    'left': left_face,
    'front': front_face,
    'right': right_face,
    'back': back_face,
    'bottom': bottom_face
}

# Now defining a function to scramble the cube
import random


def scramble_cube():
    # Defining the moves
    '''- Slice moves → Rotate only the middle layer:
- M → Middle layer (between L and R)
- E → Equatorial layer (between U and D)
- S → Standing layer (between F and B)
- Cube rotations → Rotate the entire cube:
- x → front goes up (rotation around R–L axis)
- y → front goes right (rotation around U–D axis)
- z → up goes left (rotation around F–B axis)

- Note: For slice moves and cube rotations, the same notation applies for clockwise and counter-clockwise rotations as with face turns.
'''
    M  = "L'Rx'"
    E = "M'U'M"
    S = "M'U'M"
    # So let's map out the faces when x , y , z rotations are applied
    face_turns = [ 'U', 'U\'',
                'L', 'L\'',
                'F', 'F\'',
                'R', 'R\'',
                'B', 'B\'',
                'D', 'D\'',
                'U2', 'L2', 'F2', 'R2', 'B2', 'D2',
                'U\'2', 'L\'2', 'F\'2', 'R\'2', 'B\'2', 'D\'2' ,
                M , E , S,
                'x', 'y', 'z'
                ]
    # Top Clockwise -> Rotate the top face 90 degrees clockwise = U
    # Top CounterClockwise -> Rotate the top face 90 degrees counter-clockwise = U'
    # Left Clockwise -> Rotate the left face 90 degrees clockwise = L
    # Left CounterClockwise -> Rotate the left face 90 degrees counter-clockwise = L'
    # Front Clockwise -> Rotate the front face 90 degrees clockwise = F
    # Front CounterClockwise -> Rotate the front face 90 degrees counter-clockwise = F'
    # Right Clockwise -> Rotate the right face 90 degrees clockwise = R
    # Right CounterClockwise -> Rotate the right face 90 degrees counter-clockwise = R'
    # Back Clockwise -> Rotate the back face 90 degrees clockwise = B
    # Back CounterClockwise -> Rotate the back face 90 degrees counter-clockwise = B'
    # Bottom Clockwise -> Rotate the bottom face 90 degrees clockwise = D
    # Bottom CounterClockwise -> Rotate the bottom face 90 degrees counter-clockwise = D'
    # Double Turns -> Rotate the respective face 180 degrees = U2, L2, F2, R2, B2, D2 and their counter-clockwise versions are U'2, L'2, F'2, R'2, B'2, D'2
    random.shuffle(face_turns)
    return face_turns


# Now i will define all the helper functions for the cube rotations and face turns

def front_goes_up():
    global cube
    # Store the current faces
    top = cube[0].copy()
    left = cube[1].copy()
    front = cube[2].copy()
    right = cube[3].copy()
    back = cube[4].copy()
    bottom = cube[5].copy()

    # Perform the rotation
    cube[0] = front  # Top face becomes Front face
    cube[2] = bottom  # Front face becomes Bottom face
    cube[5] = back  # Bottom face becomes Back face
    cube[4] = top  # Back face becomes Top face

    # Rotate the Left and Right faces
    cube[1] = np.rot90(left, -1)  # Rotate Left face clockwise
    cube[3] = np.rot90(right, 1)  # Rotate Right face counter-clockwise

def front_goes_left():
    global cube
    # Store the current faces
    top = cube[0].copy()
    left = cube[1].copy()
    front = cube[2].copy()
    right = cube[3].copy()
    back = cube[4].copy()
    bottom = cube[5].copy()

    # Perform the rotation
    cube[3] = front  # Right face becomes Front face
    cube[2] = left  # Front face becomes Left face
    cube[1] = back  # Left face becomes Back face
    cube[4] = right  # Back face becomes Right face

    # Rotate the Top and Bottom faces
    cube[0] = np.rot90(top, -1)  # Rotate Top face clockwise 3 times to be exact or just do one counter-clockwise
    cube[5] = np.rot90(bottom, 1)  # Rotate Bottom face clockwise

def up_goes_left():
    global cube
    # Store the current faces
    top = cube[0].copy()
    left = cube[1].copy()
    front = cube[2].copy()
    right = cube[3].copy()
    back = cube[4].copy()
    bottom = cube[5].copy()

    # Perform the rotation
    cube[1] = top  # Left face gets new values from the earlier or previous Top face of the cube ( before the rotation happen that version of top face)
    cube[0] = right  # Top face gets new value from the Right face
    cube[3] = bottom  # Right face becomes Bottom face
    cube[5] = left  # Bottom face gets Left face as left face gooes down

    # Rotate the Front and Back faces
    cube[2] = np.rot90(front, -1)  # Rotate Front face clockwise
    cube[4] = np.rot90(back, 1)  # Rotate Back face counter-clockwise

def Top_Clockwise():
    global cube
    # Store the current faces
    top = cube[0].copy()
    left = cube[1].copy()
    front = cube[2].copy()
    right = cube[3].copy()
    back = cube[4].copy()
    bottom = cube[5].copy()
    # Let's rotate the top face 90 degrees clockwise
    cube[0] = np.rot90( top , -1)
    # Now we need to rotate the adjacent faces accordingly
    left[0], front[0], right[0], back[0] = front[0], right[0], back[0], left[0]
    cube[1] = left
    cube[2] = front
    cube[3] = right
    cube[4] = back

def Top_CounterClockwise():
    global cube
    # Store the current faces
    top = cube[0].copy()
    left = cube[1].copy()
    front = cube[2].copy()
    right = cube[3].copy()
    back = cube[4].copy()
    bottom = cube[5].copy()
    # Let's rotate the top face 90 degrees counter-clockwise
    cube[0] = np.rot90( top , 1)
    # Now we need to rotate the adjacent faces accordingly
    left[0], front[0], right[0], back[0] = back[0], left[0], front[0], right[0]
    cube[1] = left
    cube[2] = front
    cube[3] = right
    cube[4] = back

def Left_Clockwise():
    global cube
    # Store the current faces of the cube and also because it makes it easier for me to read and understand and manipulate the cube
    top = cube[0].copy()
    left = cube[1].copy()
    front = cube[2].copy()
    right = cube[3].copy()
    back = cube[4].copy()
    bottom = cube[5].copy()
    # Rotate the left face 90 degrees clockwise
    cube[1] = np.rot90 ( left ,  -1)
    # Now we need to rotate the adjacent and remaining faces accordingly
    top[:,0], front[:,0], bottom[:,0], back[:,2] = back[:,2] ,top[: ,0] , front[: ,0 ] , bottom [: , 0 ]
    cube[0] = top
    cube[2] = front
    cube[4] = back
    cube[5] = bottom

def Left_CounterClockwise():
    global cube
    # Store the current faces of thecube and also because it makes it easier for me to read and understand and manipulate the cube
    top = cube[0].copy()
    left = cube[1].copy()
    front = cube[2].copy()
    right = cube[3].copy()
    back = cube[4].copy()
    bottom = cube[5].copy()
    # Rotate the left face 90 degrees counter-clockwise
    cube[1] = np.rot90 ( left , 1)
    # Now we need to rotate the adjacent and remaining faces accordingly
    top[:,0], front[:,0], bottom[:,0], back[:,2] = front[:,0], bottom[:,0], back[:,2][::-1], top[:,0][::-1]
    cube[0] = top
    cube[2] = front
    cube[4] = back
    cube[5] = bottom

def Front_Clockwise():
    global cube
    # Store the current faces of the cube and also because it makes it easier for me to read and understand and manipulate the cube
    top = cube[0].copy()
    left = cube[1].copy()
    front = cube[2].copy()
    right = cube[3].copy()
    back = cube[4].copy()
    bottom = cube[5].copy()
    # Rotate the front face 90 degrees clockwise
    cube[2] = np.rot90 ( front ,  -1)
    # Now we need to rotate the adjacent and remaining faces accordingly
    top[2,:], right[:,0], bottom[0,:], left[:,2] = left[:,2][::-1], top[2,:], right[:,0][::-1], bottom[0,:]
    cube[0] = top
    cube[1] = left
    cube[3] = right
    cube[5] = bottom
    cube[4] = back

def Front_CounterClockwise():
    global cube
    # Store the current faces of the cube and also because it makes it easier for me to read and understand and manipulate the cube
    top = cube[0].copy()
    left = cube[1].copy()
    front = cube[2].copy()
    right = cube[3].copy()
    back = cube[4].copy()
    bottom = cube[5].copy()
    # Rotate the front face 90 degrees counter clockwise
    cube[2] = np.rot90 ( front ,  1)
    # Now we need to rotate the adjacent and remaining faces accordingly
    top [ 2 : , ] , right [ : , 0] , bottom [0, :] , left [ : , 2 ] = right [ : , 0][::-1] , bottom [0, :][::-1] , left [ : , 2][::-1] , top [ 2 , :]
    cube[0] = top
    cube[1] = left
    cube[3] = right
    cube[5] = bottom
    cube[4] = back

def Right_Clockwise():
    global cube
    # Store the current faces of the cube and also because it makes it easier for me to read and understand and manipulate the cube
    top = cube[0].copy()
    left = cube[1].copy()
    front = cube[2].copy()
    right = cube[3].copy()
    back = cube[4].copy()
    bottom = cube[5].copy()
    # Rotate the right face 90 degrees clockwise
    cube[3] = np.rot90 ( right ,  -1)
    # Now we need to rotate the adjacent and remaining faces accordingly
    top[:,2], front[:,2], bottom[:,2], back[:,0] = front[:,2], bottom[:,2], back[:,0][::-1], top[:,2][::-1]
    cube[0] = top
    cube[2] = front
    cube[4] = back
    cube[5] = bottom

def Right_CounterClockwise():
    global cube
    # Store the current faces of the cube and also because it makes it easier for me to read and understand and manipulate the cube
    top = cube[0].copy()
    left = cube[1].copy()
    front = cube[2].copy()
    right = cube[3].copy()
    back = cube[4].copy()
    bottom = cube[5].copy()
    # Rotate the right face 90 degrees counter-clockwise
    cube[3] = np.rot90 ( right , 1)
    # Now we need to rotate the adjacent and remaining faces accordingly
    top[:,2], front[:,2], bottom[:,2], back[:,0] = back[:,0][::-1], top[:,2][::-1], front[:,2], bottom[:,2]
    cube[0] = top
    cube[2] = front
    cube[4] = back
    cube[5] = bottom

def Back_Clockwise():
    global cube
    # Store the current faces of the cube and also because it makes it easier for me to read and understand and manipulate the cube
    top = cube[0].copy()
    left = cube[1].copy()
    front = cube[2].copy()
    right = cube[3].copy()
    back = cube[4].copy()
    bottom = cube[5].copy()
    # Rotate the back face 90 degrees clockwise
    cube[4] = np.rot90 ( back ,  -1)
    # Now we need to rotate the adjacent and remaining faces accordingly
    top[0,:], right[:,2], bottom[2,:], left[:,0] = right[:,2][::-1], bottom[2,:], left[:,0][::-1], top[0,:]
    cube[0] = top
    cube[1] = left
    cube[3] = right
    cube[5] = bottom

def Back_CounterClockwise():
    global cube
    # Store the current faces of the cube and also because it makes it easier for me to read and understand and manipulate the cube
    top = cube[0].copy()
    left = cube[1].copy()
    front = cube[2].copy()
    right = cube[3].copy()
    back = cube[4].copy()
    bottom = cube[5].copy()
    # Rotate the back face 90 degrees counter-clockwise
    cube[4] = np.rot90 ( back , 1)
    # Now we need to rotate the adjacent and remaining faces accordingly
    top[0,:], right[:,2], bottom[2,:], left[:,0] = left[:,0], top[0,:][::-1], right[:,2], bottom[2,:][::-1]
    cube[0] = top
    cube[1] = left
    cube[3] = right
    cube[5] = bottom

def Bottom_Clockwise():
    global cube
    # Store the current faces of the cube
    top = cube[0].copy()
    left = cube[1].copy()
    front = cube[2].copy()
    right = cube[3].copy()
    back = cube[4].copy()
    bottom = cube[5].copy()
    # Rotate the bottom face 90 degrees clockwise
    cube[5] = np.rot90( bottom , -1)
    # Now we need to rotate the adjacent faces accordingly
    left[2], back[2], right[2], front[2] = front[2], left[2], back[2], right[2]
    cube[1] = left
    cube[2] = front
    cube[3] = right
    cube[4] = back

def Bottom_CounterClockwise():
    global cube
    # Store the current faces of the cube
    top = cube[0].copy()
    left = cube[1].copy()
    front = cube[2].copy()
    right = cube[3].copy()
    back = cube[4].copy()
    bottom = cube[5].copy()
    # Rotate the bottom face 90 degrees counter-clockwise
    cube[5] = np.rot90( bottom , 1)
    # Now we need to rotate the adjacent faces accordingly
    left[2], back[2], right[2], front[2] = back[2], right[2], front[2], left[2]
    cube[1] = left
    cube[2] = front
    cube[3] = right
    cube[4] = back

# Here i am going to map all the functions that are going to be used for manipulating the cube rotations and face turns
MOVE_MAP = {
    "U": Top_Clockwise,
    "U'": Top_CounterClockwise,
    "L": Left_Clockwise,
    "L'": Left_CounterClockwise,
    "F": Front_Clockwise,
    "F'": Front_CounterClockwise,
    "R": Right_Clockwise,
    "R'": Right_CounterClockwise,
    "B": Back_Clockwise,
    "B'": Back_CounterClockwise,
    "D": Bottom_Clockwise,
    "D'": Bottom_CounterClockwise,
    "x": front_goes_up, #- Rotate the entire cube as if doing an R move, but applied to the whole cube.- Front face goes up, Up face goes back, Back face goes down, etc.
    "y": front_goes_left, # Rotate the entire cube as if doing a U move, but applied to the whole cube. -  Front face goes left, Right face goes front, Back face goes right, etc.
    "z": up_goes_left # - Rotate the entire cube as if doing a F move, but applied to the whole cube and -  Up face goes left, Right face goes up, Down face goes right, etc.

}

def apply_move(move):
    if move not in MOVE_MAP:
        raise ValueError(f"Invalid move: {move}")
    MOVE_MAP[move]()

# To check if the cube is solved or not, or if the face is solved or not
def is_face_solved(face_index):
    face = cube[face_index]
    center = face[1][1]
    return np.all(face == center)

def is_cube_solved():
    return all(is_face_solved(i) for i in range(6))


