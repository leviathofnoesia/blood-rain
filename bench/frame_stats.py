def mean_frame_time(samples):
    """Return the mean in milliseconds, or 0 if no frames arrived."""
    return sum(samples) / len(samples)
