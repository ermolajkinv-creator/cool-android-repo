import java.nio.file.*;
import java.util.*;
import java.security.*;
import java.io.*;
class SignIndex {
    public static void main(String[] args) throws Exception {
        KeyStore ks = KeyStore.getInstance("PKCS12");
        char[] pass = Files.readString(Path.of(System.getenv("TERRA_PASSWORD_FILE"))).trim().toCharArray();
        try (InputStream is = Files.newInputStream(Path.of(System.getenv("TERRA_KEYSTORE")))) {ks.load(is,pass);}
        String alias=ks.aliases().nextElement();
        Signature signer=Signature.getInstance("SHA256withRSA");
        signer.initSign((PrivateKey)ks.getKey(alias,pass));
        Arrays.fill(pass,'\0');
        byte[] data=Files.readAllBytes(Path.of("catalog/plus/terra.json.gz"));
        signer.update(data);
        byte[] sig=signer.sign();
        signer.initVerify(ks.getCertificate(alias));
        signer.update(data);
        if (!signer.verify(sig)) throw new IllegalStateException();
        Files.write(Path.of("catalog/plus/terra.sig"),sig);
    }
}
