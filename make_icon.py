from PIL import Image, ImageDraw
im = Image.new("RGBA", (256, 256))
d = ImageDraw.Draw(im)
d.rounded_rectangle((0, 0, 255, 255), 56, fill="#070B1F")
d.polygon([(40,80),(150,80),(150,48),(220,100),(150,152),(150,120),(40,120)], fill="#22E4FF")
d.polygon([(216,160),(106,160),(106,128),(36,180),(106,232),(106,200),(216,200)], fill="#FF3DCB")
im.save("neon.ico", sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
