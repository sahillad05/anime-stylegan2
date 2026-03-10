"""
reduce_model_size.py
--------------------
Utilities for reducing the file size of a StyleGAN2 .pkl checkpoint.

Strategies available
--------------------
1. Generator-only extraction  – strip the Discriminator (D) and optimizer
   states that are bundled in a full training checkpoint.
2. FP16 / float16 conversion  – cast every float32 tensor to float16,
   roughly halving the binary size with minimal quality loss.
3. Combined                   – generator-only AND fp16 (smallest output).

Usage
-----
  python reduce_model_size.py --input  network-snapshot.pkl \
                               --output network-slim.pkl    \
                               --strategy combined

Requirements
------------
  pip install torch            (only for the fp16 strategy)
  pip install pickle5          (Python < 3.8 only)
"""

import argparse
import os
import pickle
import sys
from pathlib import Path

import sys
sys.path.append("D:/projects/anime-stylegan2/stylegan2-ada-pytorch")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_pkl(path: str):
    """Load a pickle file and return its contents."""
    with open(path, "rb") as f:
        return pickle.load(f)


def save_pkl(obj, path: str):
    """Save an object to a pickle file."""
    with open(path, "wb") as f:
        pickle.dump(obj, f)
    size_mb = os.path.getsize(path) / (1024 ** 2)
    print(f"  ✓ Saved → {path}  ({size_mb:.1f} MB)")


def file_size_mb(path: str) -> float:
    return os.path.getsize(path) / (1024 ** 2)


# ---------------------------------------------------------------------------
# Strategy 1 – Generator-only extraction
# ---------------------------------------------------------------------------

def extract_generator(data: dict) -> dict:
    """
    Keep only the EMA generator ('G_ema') from a full training snapshot.
    Falls back to 'G' if 'G_ema' is not present.

    A typical StyleGAN2 training .pkl has the structure:
        {'G': ..., 'D': ..., 'G_ema': ..., 'augment_pipe': ...}
    """
    if isinstance(data, dict):
        if "G_ema" in data:
            print("  • Found 'G_ema' – using exponential-moving-average generator.")
            return {"G_ema": data["G_ema"]}
        elif "G" in data:
            print("  • 'G_ema' not found – falling back to 'G'.")
            return {"G": data["G"]}
        else:
            print("  ⚠ Neither 'G_ema' nor 'G' found. Returning data unchanged.")
            return data
    else:
        # Some exports store the generator object directly (not a dict).
        print("  • Data is not a dict – storing as-is (no Discriminator to strip).")
        return data


# ---------------------------------------------------------------------------
# Strategy 2 – FP16 conversion
# ---------------------------------------------------------------------------

def convert_to_fp16(data):
    """
    Recursively walk *data* and cast every float32 tensor to float16.
    Works with torch.Tensor objects stored inside the pickle.
    Requires PyTorch to be installed.
    """
    try:
        import torch
    except ImportError:
        print("  ✗ PyTorch is not installed.  Run: pip install torch")
        print("    Skipping fp16 conversion.")
        return data

    def _cast(obj):
        if isinstance(obj, torch.Tensor):
            return obj.half() if obj.dtype == torch.float32 else obj
        if isinstance(obj, dict):
            return {k: _cast(v) for k, v in obj.items()}
        if isinstance(obj, (list, tuple)):
            casted = [_cast(v) for v in obj]
            return type(obj)(casted)
        # Handle objects with __dict__ (e.g. torch.nn.Module)
        if hasattr(obj, "__dict__"):
            for k, v in obj.__dict__.items():
                setattr(obj, k, _cast(v))
        return obj

    print("  • Converting float32 tensors → float16 …")
    return _cast(data)


def convert_module_to_fp16(data):
    """
    If the stored object is a torch.nn.Module, use the built-in .half() method.
    Otherwise fall back to the recursive tensor walker above.
    """
    try:
        import torch
    except ImportError:
        print("  ✗ PyTorch is not installed.  Run: pip install torch")
        return data

    if isinstance(data, torch.nn.Module):
        print("  • Module detected – calling .half() …")
        return data.half()
    return convert_to_fp16(data)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Reduce the size of a StyleGAN2 .pkl model file.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Strategies:
  generator_only   Strip Discriminator & optimizer states (safe for inference).
  fp16             Cast all float32 weights to float16 (~50% size reduction).
  combined         generator_only + fp16  (recommended, smallest output).
        """,
    )
    parser.add_argument(
        "--input", "-i",
        required=True,
        help="Path to the original StyleGAN2 .pkl file.",
    )
    parser.add_argument(
        "--output", "-o",
        required=True,
        help="Path for the reduced output .pkl file.",
    )
    parser.add_argument(
        "--strategy", "-s",
        choices=["generator_only", "fp16", "combined"],
        default="combined",
        help="Size-reduction strategy to apply (default: combined).",
    )

    args = parser.parse_args()

    input_path  = Path(args.input)
    output_path = Path(args.output)

    # Validate input
    if not input_path.exists():
        print(f"[ERROR] Input file not found: {input_path}")
        sys.exit(1)

    orig_size = file_size_mb(str(input_path))
    print(f"\n{'='*55}")
    print(f"  StyleGAN2 Model Size Reducer")
    print(f"{'='*55}")
    print(f"  Input    : {input_path}  ({orig_size:.1f} MB)")
    print(f"  Output   : {output_path}")
    print(f"  Strategy : {args.strategy}")
    print(f"{'='*55}\n")

    # Load
    print("[1/3] Loading model …")
    data = load_pkl(str(input_path))
    print("  ✓ Loaded successfully.")

    # Apply strategy
    print(f"\n[2/3] Applying strategy '{args.strategy}' …")

    if args.strategy == "generator_only":
        data = extract_generator(data)

    elif args.strategy == "fp16":
        data = convert_module_to_fp16(data)

    elif args.strategy == "combined":
        data = extract_generator(data)
        # The generator may be wrapped in a dict, unwrap for fp16 pass
        key = "G_ema" if isinstance(data, dict) and "G_ema" in data else "G"
        if isinstance(data, dict) and key in data:
            data[key] = convert_module_to_fp16(data[key])
        else:
            data = convert_module_to_fp16(data)

    # Save
    print(f"\n[3/3] Saving reduced model …")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    save_pkl(data, str(output_path))

    # Report
    new_size = file_size_mb(str(output_path))
    reduction = (1 - new_size / orig_size) * 100 if orig_size > 0 else 0
    print(f"\n{'='*55}")
    print(f"  Original size : {orig_size:.1f} MB")
    print(f"  New size      : {new_size:.1f} MB")
    print(f"  Reduction     : {reduction:.1f}%")
    print(f"{'='*55}\n")


if __name__ == "__main__":
    main()
