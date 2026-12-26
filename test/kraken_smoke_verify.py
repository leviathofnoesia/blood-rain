def compute_average(values, history=[]):
    total = sum(values)
    avg = total / len(values)
    history.append(avg)
    return avg
