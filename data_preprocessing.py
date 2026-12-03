
import os
import cv2
import numpy as np
from pathlib import Path
from sklearn.model_selection import train_test_split


class DataPreprocessor:

    def __init__(self, img_size=(224, 224)):
        self.img_size = img_size

    def load_image(self, image_path):
        """Load and resize image"""

        img = cv2.imread(str(image_path))

        if img is None:
            return None

        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        img = cv2.resize(img, self.img_size)

        return img

    def extract_ela_features(self, image_path, quality=90):
        """Extract Error Level Analysis features"""

        try:
            img = cv2.imread(str(image_path))

            if img is None:
                return None

            temp_path = str(image_path) + "_ela_temp.jpg"

            cv2.imwrite(
                temp_path,
                img,
                [cv2.IMWRITE_JPEG_QUALITY, quality]
            )

            compressed = cv2.imread(temp_path)

            os.remove(temp_path)

            if compressed is None:
                return None

            ela = cv2.absdiff(img, compressed)
            ela = cv2.resize(ela, self.img_size)

            return ela

        except Exception as e:
            print(f"Error processing {image_path}: {e}")
            return None

    def load_dataset_from_folder(self, folder_path, use_ela=True):

        folder_path = Path(folder_path)

        images = []
        labels = []

        class_folders = {
            'authentic': [
                'authentic', 'Authentic', 'Au', 'real', 'Real'
            ],
            'forgery': [
                'forgery', 'Forgery', 'forged', 'Forged',
                'Tp', 'fake', 'Fake'
            ]
        }

        print(f"Loading dataset from: {folder_path}")

        # Load authentic images
        authentic_loaded = False

        for folder_name in class_folders['authentic']:

            class_dir = folder_path / folder_name

            if class_dir.exists() and class_dir.is_dir():

                print(f"Found authentic images: {class_dir}")

                count = self._load_images_from_class(
                    class_dir, 0, images, labels, use_ela
                )

                print(f"Loaded {count} authentic images")

                authentic_loaded = True
                break

        if not authentic_loaded:
            print("Warning: Authentic folder not found!")

        # Load forged images
        forgery_loaded = False

        for folder_name in class_folders['forgery']:

            class_dir = folder_path / folder_name

            if class_dir.exists() and class_dir.is_dir():

                print(f"Found forged images: {class_dir}")

                count = self._load_images_from_class(
                    class_dir, 1, images, labels, use_ela
                )

                print(f"Loaded {count} forged images")

                forgery_loaded = True
                break

        if not forgery_loaded:
            print("Warning: Forged folder not found!")

        return images, labels

    def _load_images_from_class(
        self, class_dir, label, images, labels, use_ela
    ):

        count = 0

        image_extensions = [
            '*.jpg', '*.jpeg', '*.png',
            '*.JPG', '*.JPEG', '*.PNG'
        ]

        image_files = []

        for ext in image_extensions:
            image_files.extend(class_dir.glob(ext))

        for img_path in image_files:

            if use_ela:
                img = self.extract_ela_features(img_path)
            else:
                img = self.load_image(img_path)

            if img is not None:

                images.append(img)
                labels.append(label)
                count += 1

        return count

    def load_dataset(self, dataset_path, use_ela=True):

        dataset_path = Path(dataset_path)

        print("=" * 60)
        print("LOADING DATASET")
        print("=" * 60)

        train_path = dataset_path / 'train'
        test_path = dataset_path / 'test'

        if not train_path.exists():
            raise ValueError(f"Training folder not found: {train_path}")

        if not test_path.exists():
            raise ValueError(f"Test folder not found: {test_path}")

        # Load training images
        print("\n[TRAIN SET]")

        X_train_list, y_train_list = self.load_dataset_from_folder(
            train_path, use_ela
        )

        # Load testing images
        print("\n[TEST SET]")

        X_test_list, y_test_list = self.load_dataset_from_folder(
            test_path, use_ela
        )

        if len(X_train_list) == 0:
            raise ValueError("No training images loaded!")

        if len(X_test_list) == 0:
            raise ValueError("No test images loaded!")

        X_train = np.array(X_train_list, dtype=np.float32) / 255.0
        y_train = np.array(y_train_list)

        X_test = np.array(X_test_list, dtype=np.float32) / 255.0
        y_test = np.array(y_test_list)

        print("\n" + "=" * 60)
        print("DATASET SUMMARY")
        print("=" * 60)

        print(f"Training images: {len(X_train)}")
        print(f"Authentic: {np.sum(y_train == 0)}")
        print(f"Forged: {np.sum(y_train == 1)}")

        print(f"\nTesting images: {len(X_test)}")
        print(f"Authentic: {np.sum(y_test == 0)}")
        print(f"Forged: {np.sum(y_test == 1)}")

        print(f"\nImage shape: {X_train.shape[1:]}")
        print(f"ELA enabled: {use_ela}")

        print("=" * 60)

        return X_train, X_test, y_train, y_test

    def split_data(self, X, y, test_size=0.2, random_state=42):

        return train_test_split(
            X,
            y,
            test_size=test_size,
            random_state=random_state,
            stratify=y
        )

    def save_preprocessed_data(
        self, X_train, X_test, y_train, y_test, save_dir
    ):

        save_dir = Path(save_dir)
        save_dir.mkdir(exist_ok=True, parents=True)

        np.save(save_dir / 'X_train.npy', X_train)
        np.save(save_dir / 'X_test.npy', X_test)
        np.save(save_dir / 'y_train.npy', y_train)
        np.save(save_dir / 'y_test.npy', y_test)

        print("\nPreprocessed data saved successfully!")

        print(f"Location: {save_dir}")
        print(f"X_train: {X_train.shape}")
        print(f"X_test: {X_test.shape}")
        print(f"y_train: {y_train.shape}")
        print(f"y_test: {y_test.shape}")

    def load_preprocessed_data(self, save_dir):

        save_dir = Path(save_dir)

        if not save_dir.exists():
            raise ValueError(f"Directory not found: {save_dir}")

        X_train = np.load(save_dir / 'X_train.npy')
        X_test = np.load(save_dir / 'X_test.npy')
        y_train = np.load(save_dir / 'y_train.npy')
        y_test = np.load(save_dir / 'y_test.npy')

        return X_train, X_test, y_train, y_test


# MAIN PROGRAM
if __name__ == "__main__":

    preprocessor = DataPreprocessor(img_size=(224, 224))

    # Your dataset location
    dataset_path = r"C:\Users\DELL\Downloads\test"

    # Automatically create preprocessed_data inside project folder
    save_dir = Path(__file__).resolve().parent / "preprocessed_data"

    print("\nStarting image preprocessing...")

    X_train, X_test, y_train, y_test = preprocessor.load_dataset(
        dataset_path,
        use_ela=True
    )

    preprocessor.save_preprocessed_data(
        X_train,
        X_test,
        y_train,
        y_test,
        save_dir
    )

    print("\nPREPROCESSING COMPLETED SUCCESSFULLY!")
