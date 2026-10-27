import keras
from keras import layers

STUDENTS = ["mobilenetv3small", "mobilenetv2_035"]


def build_student(name, num_classes, pretrained=True, dropout=0.3, img_size=224):
    weights = "imagenet" if pretrained else None
    inp = keras.Input((img_size, img_size, 3), name="student_input")
    shape = (img_size, img_size, 3)
    if name == "mobilenetv3small":
        base = keras.applications.MobileNetV3Small(
            include_top=False, weights=weights, input_shape=shape, include_preprocessing=True
        )
        x = base(inp)
    elif name == "mobilenetv2_035":
        base = keras.applications.MobileNetV2(
            include_top=False, weights=weights, input_shape=shape, alpha=0.35
        )
        x = layers.Rescaling(1 / 127.5, offset=-1, name="student_rescale")(inp)
        x = base(x)
    else:
        raise ValueError(f"unknown student {name}; choose from {STUDENTS}")
    x = layers.GlobalAveragePooling2D(name="student_gap")(x)
    x = layers.Dropout(dropout, name="student_dropout")(x)
    out = layers.Dense(num_classes, name="student_logits")(x)
    return keras.Model(inp, out, name=f"student_{name}")
