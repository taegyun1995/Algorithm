import java.io.*;
import java.util.*;

public class P2789 {
    public static void main(String[] args) throws IOException {
        BufferedReader br = new BufferedReader(new InputStreamReader(System.in));
        String word = br.readLine();
        String forbidden = "CAMBRIDGE";

        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < word.length(); i++) {
            char ch = word.charAt(i);
            if (forbidden.indexOf(ch) == -1) {
                sb.append(ch);
            }
        }

        System.out.println(sb);
    }
}
