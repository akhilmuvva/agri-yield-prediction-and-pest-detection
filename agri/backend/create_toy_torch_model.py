import os
import torch
import torch.nn as nn

# Simple toy PyTorch model saved as a full nn.Module object
class ToyModel(nn.Module):
    def __init__(self):
        super(ToyModel, self).__init__()
        self.net = nn.Sequential(
            nn.Linear(2, 8),
            nn.ReLU(),
            nn.Linear(8, 1)
        )

    def forward(self, x):
        return self.net(x)

if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__))
    models_dir = os.path.join(here, 'models')
    os.makedirs(models_dir, exist_ok=True)
    model = ToyModel()
    model.eval()
    save_path = os.path.join(models_dir, 'toy_model.pt')
    # Save full module
    torch.save(model, save_path)
    print('Saved toy PyTorch model to', save_path)
    # Also save a TorchScript traced version (recommended for portability)
    try:
        example = torch.randn(1, 2)
        traced = torch.jit.trace(model, example)
        scripted_path = os.path.join(models_dir, 'toy_model_scripted.pt')
        torch.jit.save(traced, scripted_path)
        print('Saved TorchScript traced model to', scripted_path)
    except Exception as e:
        print('Failed to create TorchScript model:', e)
