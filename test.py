from denoising_diffusion_pytorch import Unet, GaussianDiffusion, Trainer, seed_torch
import os
import pickle
from PIL import Image
import pandas as pd


if __name__ == "__main__":

    os.environ["CUDA_VISIBLE_DEVICES"] = "2"
    results_folder = "./results/text21"
    train_num_workers = 0
    with open(os.path.join(results_folder, "params.pkl"), "rb") as f:
        params = pickle.load(f)

    model = Unet(**params["unet_dict"])

    # params["diffusion_dict"]["sampling_timesteps"] = 10

    diffusion = GaussianDiffusion(model, **params["diffusion_dict"])

    trainer = Trainer(
        diffusion,
        "test_data/image_test",
        "test_data/mask_test",
        "E:\Desktop\chathousediffusion-main\chathousediffusion-main\test_data\text_test\json.csv",
        **params["trainer_dict"],
        results_folder=results_folder,
        train_num_workers=train_num_workers,
        mode="val",
    )

    seed_torch()
    trainer.val(load_model=98)
    