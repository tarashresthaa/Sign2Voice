# app/suggestions.py
import torch, re, os

# Lazy loading - only load model when first needed
_tokenizer = None
_model = None
_model_loaded = False

def _load_model():
    """Lazy load the GPT-2 model only when first needed."""
    global _tokenizer, _model, _model_loaded
    if _model_loaded:
        return
    
    print("Loading GPT-2 model for suggestions (first time only)...")
    try:
        from transformers import GPT2Tokenizer, GPT2LMHeadModel
        _tokenizer = GPT2Tokenizer.from_pretrained("distilgpt2")
        _model = GPT2LMHeadModel.from_pretrained("distilgpt2")
        _model.eval()
        _model_loaded = True
        print("GPT-2 model loaded successfully!")
    except Exception as e:
        print(f"Warning: Failed to load GPT-2 model: {e}")
        print("Suggestions will be disabled.")
        _model_loaded = False

def _clean(tok: str) -> str:
    tok = tok.strip()
    # filter out very short or non-alpha tokens
    return tok if len(tok) > 1 and re.fullmatch(r"[A-Za-z']+", tok) else ""

def get_suggestions(context: str, k: int = 3):
    """
    Return up to k high-probability next-word suggestions
    based on GPT-2's softmax of the very next token.
    Always quick; no sampling loops.
    """
    # Lazy load model on first use
    _load_model()
    
    if not _model_loaded or _model is None or _tokenizer is None:
        return []  # Return empty if model failed to load
    
    context = context.strip()
    if not context:
        return []

    try:
        # Encode context
        input_ids = _tokenizer.encode(context, return_tensors="pt")

        # Get logits for next token
        with torch.no_grad():
            logits = _model(input_ids).logits
        next_logits = logits[0, -1]

        # Top-k probabilities (grab a few extra for filtering)
        top_k = torch.topk(next_logits, k * 4)     # more to allow filtering
        tokens = top_k.indices.tolist()

        suggestions = []
        for tid in tokens:
            word = _clean(_tokenizer.decode([tid]))
            if word and word not in suggestions:
                suggestions.append(word)
            if len(suggestions) >= k:
                break
        return suggestions
    except Exception as e:
        print(f"Error generating suggestions: {e}")
        return []
