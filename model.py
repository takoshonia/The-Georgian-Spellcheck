"""
Character-level sequence-to-sequence model for Georgian spellchecking
"""
import torch
import torch.nn as nn
import torch.nn.functional as F


class Encoder(nn.Module):
    """Encoder LSTM that processes input sequence"""
    
    def __init__(self, vocab_size, embed_dim, hidden_dim, num_layers, dropout=0.2):
        super(Encoder, self).__init__()
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers
        
        self.embedding = nn.Embedding(vocab_size, embed_dim)
        self.lstm = nn.LSTM(embed_dim, hidden_dim, num_layers, 
                           batch_first=True, dropout=dropout if num_layers > 1 else 0)
        
    def forward(self, x):
        """
        Args:
            x: (batch_size, seq_len)
        Returns:
            output: (batch_size, seq_len, hidden_dim)
            hidden: Tuple of (h_n, c_n) with shape (num_layers, batch_size, hidden_dim)
        """
        embedded = self.embedding(x)  # (batch_size, seq_len, embed_dim)
        output, hidden = self.lstm(embedded)
        return output, hidden


class Decoder(nn.Module):
    """Decoder LSTM that generates corrected sequence"""
    
    def __init__(self, vocab_size, embed_dim, hidden_dim, num_layers, dropout=0.2):
        super(Decoder, self).__init__()
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers
        self.vocab_size = vocab_size
        
        self.embedding = nn.Embedding(vocab_size, embed_dim)
        self.lstm = nn.LSTM(embed_dim, hidden_dim, num_layers,
                           batch_first=True, dropout=dropout if num_layers > 1 else 0)
        self.fc = nn.Linear(hidden_dim, vocab_size)
        
    def forward(self, x, hidden):
        """
        Args:
            x: (batch_size, 1) - single character input
            hidden: Tuple of (h_n, c_n) from encoder
        Returns:
            output: (batch_size, vocab_size) - logits
            hidden: Updated hidden state
        """
        embedded = self.embedding(x)  # (batch_size, 1, embed_dim)
        output, hidden = self.lstm(embedded, hidden)
        output = self.fc(output.squeeze(1))  # (batch_size, vocab_size)
        return output, hidden


class Seq2SeqSpellChecker(nn.Module):
    """Complete sequence-to-sequence model for spellchecking"""
    
    def __init__(self, vocab_size, embed_dim=128, hidden_dim=256, 
                 num_layers=2, dropout=0.2, max_length=50):
        super(Seq2SeqSpellChecker, self).__init__()
        self.vocab_size = vocab_size
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers
        self.max_length = max_length
        
        self.encoder = Encoder(vocab_size, embed_dim, hidden_dim, num_layers, dropout)
        self.decoder = Decoder(vocab_size, embed_dim, hidden_dim, num_layers, dropout)
        
    def forward(self, src, trg=None, teacher_forcing_ratio=0.5):
        """
        Forward pass of the model.
        
        Args:
            src: (batch_size, src_len) - input (corrupted) words
            trg: (batch_size, trg_len) - target (correct) words (for training)
            teacher_forcing_ratio: Probability of using teacher forcing
        
        Returns:
            output: (batch_size, trg_len, vocab_size) - predictions
        """
        batch_size = src.size(0)
        
        # Encode source sequence
        encoder_output, encoder_hidden = self.encoder(src)
        
        # Initialize decoder hidden state with encoder hidden state
        decoder_hidden = encoder_hidden
        
        # Start token index (assumes 1 is <START>)
        decoder_input = torch.ones(batch_size, 1, dtype=torch.long, device=src.device)
        
        # Determine maximum output length
        if trg is not None:
            max_len = trg.size(1)
        else:
            max_len = self.max_length
        
        outputs = []
        
        for t in range(max_len):
            # Decode one step
            decoder_output, decoder_hidden = self.decoder(decoder_input, decoder_hidden)
            outputs.append(decoder_output)
            
            # Decide whether to use teacher forcing
            if trg is not None and torch.rand(1).item() < teacher_forcing_ratio:
                decoder_input = trg[:, t:t+1]  # Use target token
            else:
                # Use predicted token
                decoder_input = decoder_output.argmax(dim=1, keepdim=True)
            
            # Stop if all sequences have generated <END> token (2)
            if trg is None and (decoder_input == 2).all():
                break
        
        return torch.stack(outputs, dim=1)  # (batch_size, max_len, vocab_size)

