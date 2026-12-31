import torch
if not torch.cuda.is_available():raise SystemExit('CUDA nem elérhető.')
x=torch.ones((8,8),device='cuda')
if (x@x).sum().item()!=512:raise SystemExit('A GPU számítás hibás.')
torch.cuda.synchronize()
print(torch.cuda.get_device_name(0))
