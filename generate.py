import sys
from crossword import Crossword, Variable


class CrosswordCreator():

    def __init__(self, crossword):
        """
        Create new CSP crossword generate.
        """
        self.crossword = crossword
        self.domains = {
            var: self.crossword.words.copy() # Each variable can be assigned any word initially
            for var in self.crossword.variables
        }

    def letter_grid(self, assignment):
        """
        Return 2D array representing a given assignment.
        """
        # Create a 2D grid of the same size as the crossword, filled with None
        letters = [
            [None for _ in range(self.crossword.width)] # One row with 'width' number of cells
            for _ in range(self.crossword.height) # Repeat for each row (height)
        ]
        # Loop through each variable and its assigned word in the assignment dictionary
        for variable, word in assignment.items():
            direction = variable.direction # Get direction (ACROSS or DOWN) of the variable
            # Place each letter of the word into the correct cell of the grid
            for k in range(len(word)):
         # Calculate row index:
        # If direction is DOWN, row increases by k; otherwise stays the same
                i = variable.i + (k if direction == Variable.DOWN else 0)
        # Calculate column index:
        # If direction is ACROSS, column increases by k; otherwise stays the same
                j = variable.j + (k if direction == Variable.ACROSS else 0)

                # Place the letter at position (i, j)
                letters[i][j] = word[k]

        # Return the filled-in grid
        return letters

    def print(self, assignment):
        """
        Print crossword assignment to the terminal.
        """
        # Get the 2D grid of letters for the current assignment
        letters = self.letter_grid(assignment)
        # Loop through each row of the crossword grid
        for i in range(self.crossword.height):
            # Loop through each column in the current row
            for j in range(self.crossword.width):
                # Check if the cell at (i, j) is part of the crossword structure (not a block)
                if self.crossword.structure[i][j]:
                    # Print the letter at (i, j), or a space if there is no letter assigned
                    print(letters[i][j] or " ", end="")
                else:
                    # If the cell is a block (black square), print a solid block character
                    print("█", end="")
            # After each row, print a newline to move to the next line
            print()

    def save(self, assignment, filename):
        """
        Save crossword assignment to an image file.
        """
        from PIL import Image, ImageDraw, ImageFont
        cell_size = 100 # Size (pixels) of each crossword cell (square)
        cell_border = 2  # Thickness of the border around each cell
        interior_size = cell_size - 2 * cell_border # Size of the inside area excluding borders
        letters = self.letter_grid(assignment) # Get the 2D grid of letters for current assignment

        # Create a new blank image (canvas) with RGBA mode (allows transparency)
        # Dimensions: width * cell_size by height * cell_size (pixels)
        # Background color is black
        img = Image.new(
            "RGBA",
            (self.crossword.width * cell_size,
             self.crossword.height * cell_size),
            "black"
        )
        # Load the font from the given file path with size 80
        font = ImageFont.truetype("assets/fonts/OpenSans-Regular.ttf", 80)
        # Create a drawing object to draw on the image
        draw = ImageDraw.Draw(img)

        # Loop through each cell in the crossword grid by rows (i) and columns (j)
        for i in range(self.crossword.height):
            for j in range(self.crossword.width):
                
                # Define the rectangle (cell) coordinates as two points: top-left and bottom-right
                rect = [

                    # Top-left corner (x, y) of cell: column * cell_size + border, row * cell_size + border
                    (j * cell_size + cell_border,
                     i * cell_size + cell_border),

                     # Bottom-right corner (x, y) of cell: next column * cell_size - border, next row * cell_size - border
                    ((j + 1) * cell_size - cell_border,
                     (i + 1) * cell_size - cell_border)
                ]
                # Check if this position in the crossword structure is a white cell (not a block)
                if self.crossword.structure[i][j]:
                    # Draw a filled white rectangle for this cell
                    draw.rectangle(rect, fill="white")
                        # If there is a letter assigned to this cell, draw it centered inside the rectangle
                    if letters[i][j]:
                         # Get bounding box (x0, y0, width, height) of the letter using the font
                        _, _, w, h = draw.textbbox((0, 0), letters[i][j], font=font)
                        draw.text(
                            # Calculate x and y positions to center the letter inside the rectangle
                            (rect[0][0] + ((interior_size - w) / 2),
                             rect[0][1] + ((interior_size - h) / 2) - 10),
                            
                             # Draw the letter in black font at the calculated position
                            letters[i][j], fill="black", font=font
                        )
# After all cells processed, save the final image to disk
        img.save(filename)

    def solve(self):
        """
        Enforce node and arc consistency, and then solve the CSP.
        """
        # Enforce node consistency to remove values from domains that violate unary constraints
        self.enforce_node_consistency()
        
        # Enforce arc consistency (AC-3 algorithm) to remove values from domains that violate binary constraints between variables
        self.ac3()

       # Start backtracking search with an empty assignment to find a complete and consistent solution
        return self.backtrack(dict())

    def enforce_node_consistency(self):
        """
        Update `self.domains` such that each variable is node-consistent.
        (Remove any values that are inconsistent with a variable's unary
         constraints; in this case, the length of the word.)
        """
        # For each variable (slot) in the crossword
        for var in self.domains:
            # Keep only words that exactly match the length required by this variable
            self.domains[var] = {word for word in self.domains[var] if len(word) == var.length}  

    def revise(self, x, y):
        """
        Make variable `x` arc consistent with variable `y`.
        To do so, remove values from `self.domains[x]` for which there is no
        possible corresponding value for `y` in `self.domains[y]`.

        Return True if a revision was made to the domain of `x`; return
        False if no revision was made.
        """
        revised = False # Starts as False; becomes True if we remove any words from x's list

        # Find where x and y cross; i = position in x, j = position in y
        overlap = self.crossword.overlaps.get((x, y))

        # If x and y don’t intersect, there’s nothing to do, so return False
        if overlap is None:
            return False

        i, j = overlap # The letters in x and y that must be the same
        to_remove = set() # Set to hold words from x's domain that must be removed

        # Check every possible word for x to see if it works with y
        for word1 in self.domains[x]:

            # Is there at least one word in y where the crossing letter matches
            if not any(word1[i] == word2[j] for word2 in self.domains[y]):
                # If no match in y, put word1 in the trash and mark revised True
                to_remove.add(word1)
                revised = True 
        # remove the words from x that cannot fit with y
        self.domains[x] -= to_remove
        # True if we removed anything, or False if nothing changed
        return revised

    def ac3(self, arcs=None):
        """
        Update `self.domains` such that each variable is arc consistent.
        If `arcs` is None, begin with initial list of all arcs in the problem.
        Otherwise, use `arcs` as the initial list of arcs to make consistent.

        Return True if arc consistency is enforced and no domains are empty;
        return False if one or more domains end up empty.
        """
    # If no specific arcs given, start with all pairs of variables and their neighbors
        if arcs is None:
            queue = [
                (x, y) # A pair showing x should be consistent with neighbor y
                for x in self.crossword.variables
                for y in self.crossword.neighbors(x)
            ]
        else:
            # Otherwise, use the given list of arcs as the starting queue
            queue = list(arcs)
        # Keep processing until there are no arcs left to check
        while queue:
            # Take the first arc (x, y) from the queue
            x, y = queue.pop(0)

             # Try to make x consistent with y by removing incompatible words
            if self.revise(x, y):
                # If x’s list becomes empty, there’s no possible solution
                if len(self.domains[x]) == 0:
                    return False
            # If we removed words from x, its neighbors might be affected
            # So add all arcs (neighbor, x) back to the queue except for y
                for z in self.crossword.neighbors(x):
                    if z != y:
                        queue.append((z, x))
        
         # If the queue is empty and no domains are empty, arc consistency is done
        return True

    def assignment_complete(self, assignment):
        """
        Return True if `assignment` is complete (i.e., assigns a value to each
        crossword variable); return False otherwise.
        """
        # Compare the set of assigned variables with all variables in the crossword
        return set(assignment.keys()) == self.crossword.variables

    def consistent(self, assignment):
        """
        Return True if `assignment` is consistent (i.e., words fit in crossword
        puzzle without conflicting characters); return False otherwise.
        """
        # Get all the words that have been assigned so far
        words = list(assignment.values())

        # Words must be unique; if duplicates exist, it’s not consistent
        if len(words) != len(set(words)):
            return False 

        # Check each assigned variable and its word
        for var, word in assignment.items():
            # The word must have the correct length for this variable
            if len(word) != var.length:
                return False # Word length mismatch

            # Check all neighbors to ensure overlapping letters match
            for neighbor in self.crossword.neighbors(var):
                # Skip neighbors that haven’t been assigned yet
                if neighbor not in assignment:
                    continue

                # Get positions where var and neighbor overlap
                i, j = self.crossword.overlaps.get((var, neighbor))
                        
                # If overlapping letters don’t match, it’s inconsistent        
                if word[i] != assignment[neighbor][j]:
                    return False
        # If all checks pass, the assignment is consistent
        return True

    def order_domain_values(self, var, assignment):
        """
        Return a list of values in the domain of `var`, in order by
        the number of values they rule out for neighboring variables.
        The first value in the list, for example, should be the one
        that rules out the fewest values among the neighbors of `var`.
        """
        # Count how many neighbor options would be eliminated if we choose this value
        def count_ruled_out(value):
            count = 0
            # Check each neighbor of var
            for neighbor in self.crossword.neighbors(var):
                # Skip neighbors that already have a word assigned
                if neighbor in assignment:
                    continue

                # Get the overlap positions between var and neighbor
                overlap = self.crossword.overlaps.get((var, neighbor))
                if overlap is None:
                    continue
                i, j = overlap

                # Check each possible word in the neighbor's domain
                for neighbor_word in self.domains[neighbor]:

                    # If the letters don’t match at the overlap, neighbor_word would be eliminated
                    if value[i] != neighbor_word[j]:
                        count += 1 # Count how many neighbor options this value rules out
            return count # Total number of neighbor options ruled out by this word

        # Sort var’s possible words so that the least constraining options come first
        return sorted(self.domains[var], key=count_ruled_out)

    def select_unassigned_variable(self, assignment):
        """
        Return an unassigned variable not already part of `assignment`.
        Choose the variable with the minimum number of remaining values
        in its domain. If there is a tie, choose the variable with the highest
        degree. If there is a tie, any of the tied variables are acceptable
        return values.
        """
        # Make a list of variables that haven’t been assigned yet
        unassigned = [v for v in self.crossword.variables if v not in assignment]
        # Pick the variable with:
        # 1. Fewest remaining domain values (Minimum Remaining Values)
        # 2. Most neighbors (degree heuristic, tie-breaker)
        return min(
            unassigned,
            key=lambda var: (len(self.domains[var]),  # How many words are left for this variable
                             -len(self.crossword.neighbors(var))) # Negative of neighbors count, so higher degree comes first
        )

    def backtrack(self, assignment):
        """
        Using Backtracking Search, take as input a partial assignment for the
        crossword and return a complete assignment if possible to do so.

        `assignment` is a mapping from variables (keys) to words (values).

        If no assignment is possible, return None.
        """
        # If all variables are assigned, we’re done; return the assignment
        if self.assignment_complete(assignment):
            return assignment
        # Pick the next variable to assign, using MRV and degree heuristics
        var = self.select_unassigned_variable(assignment)

        # Try each possible word for this variable, ordered by least constraining value
        for value in self.order_domain_values(var, assignment):
            # Copy the current assignment and add the new word
            new_assignment = assignment.copy()
            new_assignment[var] = value

            # Only proceed if the assignment is still consistent
            if self.consistent(new_assignment):
                # Recursively try to complete the assignment
                result = self.backtrack(new_assignment)
                # If a solution is found, return it immediately
                if result is not None:
                    return result
# If no word works for this variable, return None to backtrack
        return None

def main():

    # Check usage
    if len(sys.argv) not in [3, 4]:
        sys.exit("Usage: python generate.py structure words [output]")

    # Parse command-line arguments
    structure = sys.argv[1]
    words = sys.argv[2]
    output = sys.argv[3] if len(sys.argv) == 4 else None

    # Generate crossword
    crossword = Crossword(structure, words)
    creator = CrosswordCreator(crossword)
    assignment = creator.solve()

    # Print result
    if assignment is None:
        print("No solution.")
    else:
        creator.print(assignment)
        if output:
            creator.save(assignment, output)


if __name__ == "__main__":
    main()