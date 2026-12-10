def visible_runs(length, strokes):
    cells = [0] * length
    for first, last, color in strokes:
        for i in range(first, last):
            if i < length:
                cells[i] = color
    runs = []
    i = 0
    while i < length:
        j = i
        while j < length and cells[j] == cells[i]:
            j += 1
        if cells[i] != 0:
            runs.append([i, j - 1, cells[i]])
        i = j
    return runs
