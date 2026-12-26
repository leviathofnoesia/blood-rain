def mean_frame_time(samples):
    """Return the mean in milliseconds, or 0 if no frames arrived."""
    if not samples:
        return 0
    return sum(samples) / len(samples)


def frame_summary(samples):
    return {"mean_ms": mean_frame_time(samples), "frames": len(samples)}
